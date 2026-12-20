# app.py
# Web interface for the SBI Banking Chat Assistant (demo).
# Answers come from chatbot.py. This file only handles the layout and music.

import os

import pandas as pd
import streamlit as st

import chatbot as bot

st.set_page_config(
    page_title="SBI Banking Assistant (Demo)",
    page_icon="🏦",
    layout="wide",
    initial_sidebar_state="expanded",
)

SBI_BLUE = "#1a3c6e"
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
MUSIC_FILE = os.path.join(BASE_DIR, "assets", "background.mp3")

st.markdown(f"""
<style>
    .stApp {{ background: #f4f6fa; }}
    .block-container {{ padding-top: 1.5rem; max-width: 1000px; }}
    .hero {{
        background: linear-gradient(135deg, {SBI_BLUE}, #2e5ea8);
        color: white; border-radius: 16px; padding: 22px 26px; margin-bottom: 18px;
        box-shadow: 0 4px 14px rgba(26, 60, 110, 0.25);
    }}
    .hero h1 {{ color: white; font-size: 1.7rem; margin: 0 0 4px 0; }}
    .hero p {{ color: #dbe6f7; margin: 0; font-size: 0.95rem; }}
    [data-testid="stMetric"] {{
        background: white; border-radius: 12px; padding: 14px;
        box-shadow: 0 1px 4px rgba(0,0,0,0.07);
    }}
    .stButton > button {{
        border-radius: 20px; border: 1px solid {SBI_BLUE};
        color: {SBI_BLUE}; background: white;
    }}
    .stButton > button:hover {{
        background: {SBI_BLUE}; color: white; border-color: {SBI_BLUE};
    }}
    section[data-testid="stSidebar"] {{ background: #eef3fb; }}
</style>
""", unsafe_allow_html=True)

QUICK_QUESTIONS = [
    "What is my balance?",
    "What are the ATM charges?",
    "Show my last transaction",
    "Is GST applied on charges?",
]

# Keep each customer's chat separate
if "history" not in st.session_state:
    st.session_state.history = {}


# ---------- Sidebar: music, customer and SBI notices ----------

with st.sidebar:
    st.markdown("### 🎵 Background music")
    music_on = st.toggle("Play slow music", value=False)
    if music_on:
        if os.path.exists(MUSIC_FILE):
            with open(MUSIC_FILE, "rb") as audio_file:
                st.audio(audio_file.read(), format="audio/mpeg", autoplay=True)
            st.caption("If it doesn't start by itself, press play above.")
        else:
            st.warning("Music file not found. Check that assets/background.mp3 exists on GitHub.")

    st.divider()

    st.markdown("### 👤 Customer")
    customer_ids = sorted(bot.accounts["customer_id"].unique())
    customer_id = st.selectbox("Choose a fake customer", customer_ids)

    mine = bot.accounts[bot.accounts["customer_id"] == customer_id]

    # Show a total balance if the accounts file has a balance column
    balance_columns = [c for c in mine.columns if "bal" in c.lower()]
    if balance_columns:
        total = pd.to_numeric(mine[balance_columns[0]], errors="coerce").sum()
        st.metric("Total balance", f"₹{total:,.2f}")

    st.dataframe(mine, hide_index=True)

    st.markdown("### 🏦 SBI notices")
    st.caption("Answers are based only on these notices.")

    # Group the notice passages by notice name
    notices = {}
    for source, text in bot.CHUNKS:
        notices.setdefault(source, []).append(text)

    for source, parts in notices.items():
        body = " ".join(parts)
        preview = body[:350] + ("..." if len(body) > 350 else "")
        with st.expander(source):
            st.write(preview)


# ---------- Main area: chat ----------

st.markdown("""
<div class="hero">
    <h1>🏦 SBI Banking Assistant</h1>
    <p>Ask about your accounts, transactions and SBI charges.
       Demo only: all customer data is fake.</p>
</div>
""", unsafe_allow_html=True)

chat = st.session_state.history.setdefault(customer_id, [])

st.markdown("**Quick questions**")
columns = st.columns(len(QUICK_QUESTIONS))
for column, question_text in zip(columns, QUICK_QUESTIONS):
    column.button(
        question_text,
        key=f"quick_{question_text}",
        on_click=lambda q=question_text: st.session_state.update(pending=q),
    )

if st.button("Clear chat"):
    chat.clear()
    st.rerun()

pending = st.session_state.pop("pending", None)
typed = st.chat_input("Ask about your account or SBI charges")
question = pending or typed

if question:
    chat.append({"role": "user", "text": question})
    with st.spinner("Checking SBI notices and your data..."):
        answer = bot.ask_bot(question, customer_id)
    chat.append({"role": "assistant", "text": answer})

for message in chat:
    avatar = "🧑" if message["role"] == "user" else "🏦"
    with st.chat_message(message["role"], avatar=avatar):
        st.write(message["text"])

if not chat:
    st.info("Pick a quick question above or type your own below.")
