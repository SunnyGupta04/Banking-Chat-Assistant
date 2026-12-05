# The web page: pick a fake customer, then chat.
import pandas as pd
import streamlit as st
from chatbot import ask_bot

st.set_page_config(page_title="SBI Banking Chat Assistant (Demo)")
st.title("Personalized Banking Chat Assistant (Demo)")
st.caption("All customer data is fake. Answers are based on SBI public notices.")

customers = pd.read_csv("data/customers.csv")
customer_ids = sorted(customers["customer_id"].unique())
customer_id = st.selectbox("Choose a fake customer", customer_ids)

if "messages" not in st.session_state:
    st.session_state.messages = []

for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.write(msg["content"])

question = st.chat_input("Ask about your account or SBI charges")
if question:
    st.session_state.messages.append({"role": "user", "content": question})
    with st.chat_message("user"):
        st.write(question)
    with st.chat_message("assistant"):
        with st.spinner("Thinking..."):
            answer = ask_bot(question, customer_id)
        st.write(answer)
    st.session_state.messages.append({"role": "assistant", "content": answer})