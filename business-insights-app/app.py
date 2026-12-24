"""Streamlit app. Run: streamlit run app.py"""
import pandas as pd
import streamlit as st

from insights import breakdown, clean, metrics, monthly
from make_data import make_data
from narrative import narrate

st.title("AI-Assisted Business Insights")
upload = st.file_uploader("Upload a sales CSV (leave empty to use the sample)", type="csv")
try:
    df, checks = clean(pd.read_csv(upload) if upload else make_data())
except Exception as e:
    st.error(f"Could not use this file: {e}")
    st.stop()

m = metrics(df)
st.subheader("Data checks")
st.json(checks)
a, b, c = st.columns(3)
a.metric("Total revenue", m["total_revenue"])
b.metric("Orders", m["order_count"])
c.metric("Average order value", m["average_order_value"])
st.subheader("Monthly revenue")
st.line_chart(monthly(df))
st.subheader("Revenue by category")
st.bar_chart(breakdown(df, "category"))
st.subheader("Revenue by region")
st.bar_chart(breakdown(df, "region"))

st.subheader("Executive summary")
context = st.text_area("Business context (optional)")
st.caption("If a model is configured, the context and summary metrics are sent to it. Raw rows are not.")
if st.button("Write summary"):
    summary, questions, source = narrate(m, context)
    st.text(summary)
    st.caption(f"Source: {source}")
    for q in questions:
        st.text(f"- {q}")
