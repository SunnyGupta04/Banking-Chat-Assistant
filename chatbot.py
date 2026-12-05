# chatbot.py
# Sends the customer's question, the most relevant SBI notice passages,
# and the customer's data to Groq. Picks a working model automatically
# and retries when Groq returns a temporary or model-related error.

import os
import re
import time

import groq
import pandas as pd
from dotenv import load_dotenv
from groq import Groq

# ---------- Setup ----------

load_dotenv(override=True)  # reads .env locally; override=True makes .env win over old keys


def get_api_key():
    """Read the key from .env (on your computer) or from Streamlit secrets (on the website)."""
    key = os.getenv("GROQ_API_KEY")
    if not key:
        try:
            import streamlit as st
            key = st.secrets["GROQ_API_KEY"]
        except Exception:
            key = None
    return key


# If the key is missing, the app still starts and shows a clear message when a question is asked.
client = Groq(api_key=get_api_key() or "missing-key")

# Models to try first, best choice at the top. The app uses the first one your key can access.
PREFERRED_MODELS = [
    "openai/gpt-oss-20b",
    "llama-3.3-70b-versatile",
    "llama-3.1-8b-instant",
]
# Names containing these words are not chat models, so they are skipped
NON_CHAT_WORDS = ("whisper", "guard", "tts", "embed", "orpheus")

MAX_ATTEMPTS = 4           # how many times to retry a failed request
CHUNK_SIZE = 1000          # characters per passage
TOP_CHUNKS = 4             # passages sent with each question
MAX_RULES_CHARS = 5000     # limit on the rules text sent with each question

STOP_WORDS = {
    "what", "the", "is", "for", "and", "are", "after", "with", "how",
    "much", "does", "this", "that", "from", "my", "can", "you", "tell", "of", "a",
}

# Everyday words mapped to the wording used in the SBI notices
EXPAND = {
    "protect": "privacy",
    "personal": "privacy",
    "confidential": "privacy",
    "secure": "privacy",
    "security": "privacy",
    "data": "privacy",
}

SYSTEM_PROMPT = """You are a personal banking assistant for a demo.
Rules you must follow:
1. Answer ONLY from the SBI passages and the customer data given to you.
2. If the passages do not contain the answer, say "I don't know. Please check the latest SBI notice or contact your branch."
3. When you quote a fee, name the notice and its date, and say whether GST applies.
4. If several passages give different fees for the same thing, use the most recent notice and say the older one was replaced.
5. Discuss only the customer whose data is provided. Never reveal other customers.
6. Do not give investment or legal advice. Keep answers short and clear.
7. For ATM and account charges, state which ATM (SBI or other bank) and which account type the fee applies to. If the question does not say, ask the user before giving a number.
8. When answering about transactions, quote the date, amount and details exactly as they appear in the CUSTOMER TRANSACTIONS list. Do not say something matches a record unless you have read that exact row. If you cannot find it, say so."""


# ---------- Model selection ----------

_working_model = None  # remembers the model that last worked


def list_chat_models():
    """Ask Groq which models this key can use. Returns an empty list if that fails."""
    try:
        ids = [model.id for model in client.models.list().data]
    except Exception:
        return []
    return [m for m in ids if not any(word in m.lower() for word in NON_CHAT_WORDS)]


def choose_model(exclude=()):
    """Pick the best model that is not in the exclude list."""
    available = list_chat_models()
    # Preferred models that the key can use come first, then any other available chat model
    candidates = [m for m in PREFERRED_MODELS if m in available]
    candidates += [m for m in available if m not in candidates]
    if not candidates:
        candidates = PREFERRED_MODELS[:]  # if the list could not be fetched, try the preferred names
    for model in candidates:
        if model not in exclude:
            return model
    return None


# ---------- Load data ----------

raw_rules = open("data/sbi_rules.txt", encoding="utf-8").read()

accounts = pd.read_csv("data/customers.csv")

# Read transactions as text so blank cells stay blank, then sort by a real date column
transactions = pd.read_csv("data/transactions.csv", dtype=str, keep_default_na=False)
transactions["DATE_PARSED"] = pd.to_datetime(transactions["DATE"], dayfirst=True)
transactions = transactions.sort_values("DATE_PARSED")


# ---------- Notice passages ----------

def make_chunks(text):
    """Split each notice into fixed-size pieces, each tagged with its notice name."""
    chunks = []
    for part in text.split("=== SOURCE: "):
        if not part.strip():
            continue
        source, _, body = part.partition(" ===")
        body = re.sub(r"\s+", " ", body).strip()
        for start in range(0, len(body), CHUNK_SIZE):
            chunks.append((source.strip(), body[start:start + CHUNK_SIZE]))
    return chunks


CHUNKS = make_chunks(raw_rules)


def pick_chunks(question):
    """Return the passages that share the most meaningful words with the question."""
    words = {w for w in re.findall(r"[a-z]{3,}", question.lower()) if w not in STOP_WORDS}
    words |= {EXPAND[w] for w in words if w in EXPAND}

    scored = []
    for source, text in CHUNKS:
        lower_text = text.lower()
        score = sum(lower_text.count(w) for w in words)
        scored.append((score, source, text))

    scored.sort(key=lambda item: item[0], reverse=True)

    return [
        f"=== SOURCE: {source} ===\n{text}"
        for score, source, text in scored[:TOP_CHUNKS]
        if score > 0
    ]


# ---------- Calling Groq with automatic recovery ----------

def call_groq(messages):
    """Send the messages to Groq. Switches model or retries when a fixable error happens."""
    global _working_model
    tried = set()
    model = _working_model or choose_model()
    last_error = None

    for attempt in range(MAX_ATTEMPTS):
        if model is None:
            break
        try:
            response = client.chat.completions.create(
                model=model,
                temperature=0,
                messages=messages,
            )
            _working_model = model
            return response.choices[0].message.content or "No answer came back. Please ask again."

        except groq.AuthenticationError:
            # A wrong key cannot be fixed by the app, so explain it clearly
            return ("The Groq API key was not accepted. Check GROQ_API_KEY in your .env file "
                    "(or in the Streamlit app secrets if the app is online).")

        except (groq.NotFoundError, groq.BadRequestError) as error:
            # This model is unavailable or rejected the request, so try another model
            last_error = error
            tried.add(model)
            _working_model = None
            model = choose_model(exclude=tried)

        except (groq.RateLimitError, groq.APIConnectionError) as error:
            # Too many requests or a network problem: wait a little and try again
            last_error = error
            time.sleep(2 ** attempt)

        except groq.APIStatusError as error:
            # Groq's server had a problem: wait and try again
            last_error = error
            time.sleep(2 ** attempt)

    return ("Sorry, the chatbot could not get an answer right now. "
            f"Please try again in a minute. Details: {last_error}")


def ask_bot(question, customer_id):
    """Answer one question for one customer. Returns the answer as text."""
    my_accounts = accounts[accounts["customer_id"] == customer_id].to_string(index=False)
    my_transactions = (
        transactions[transactions["customer_id"] == customer_id]
        .drop(columns=["DATE_PARSED"])
        .to_string(index=False)
    )

    rules = "\n\n".join(pick_chunks(question))[:MAX_RULES_CHARS]

    context = (
        f"SBI RULES:\n{rules}\n\n"
        f"CUSTOMER ACCOUNTS:\n{my_accounts}\n\n"
        f"CUSTOMER TRANSACTIONS:\n{my_transactions}"
    )

    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": f"{context}\n\nQUESTION: {question}"},
    ]
    return call_groq(messages)