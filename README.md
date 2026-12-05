# AI-Powered Personalized Banking Chat Assistant

A free, open-source chat assistant that answers questions about SBI public fee notices.

**Tech stack:** Python, Streamlit (web chat page), Groq API free tier (AI replies).

## Rules of this project

- Knowledge comes only from the SBI public fee notices placed in the `data/` folder.
- All customer data is **fake**. No real customer information is used.
- The Groq API key is stored in a `.env` file, never in the code.

## Setup (will be completed in later steps)

1. Create a `.env` file by copying `.env.example` and adding your Groq key.
2. Install libraries: `pip install -r requirements.txt`
3. Run the app: `streamlit run app.py` (app not written yet)
