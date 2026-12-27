import pandas as pd
import streamlit as st

st.set_page_config(page_title="Budget Dashboard", page_icon="💰")
st.title("💰 Monthly Budget Dashboard")

uploaded = st.file_uploader("Upload your bank CSV", type="csv")
if uploaded is not None:
    df = pd.read_csv(uploaded)
else:
    df = pd.DataFrame({
        "category": ["Rent", "Groceries", "Transport", "Fun"],
        "amount": [1200, 430, 160, 210],
    })

limit = st.slider("Highlight anything over", 0, 2000, 500)
st.bar_chart(df, x="category", y="amount")
st.dataframe(df[df["amount"] > limit])
st.metric("Total", f"${df['amount'].sum():,.2f}")
