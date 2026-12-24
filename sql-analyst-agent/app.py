"""Streamlit UI. Run: streamlit run app.py"""
import os
import uuid

import pandas as pd
import streamlit as st
from langgraph.types import Command

from agent import build_agent
from database import build_demo_db

st.title("Agentic SQL Analyst Assistant")
if not (os.getenv("LLM_API_KEY") and os.getenv("LLM_MODEL")):
    st.error("Set LLM_API_KEY and LLM_MODEL (see .env.example).")
    st.stop()


@st.cache_resource
def get_agent():
    if not os.path.exists("demo.db"):
        build_demo_db("demo.db")
    return build_agent("demo.db")


agent = get_agent()
question = st.text_input("Ask a business question", "What is the total revenue by region?")
if st.button("Generate SQL"):
    st.session_state.config = {"configurable": {"thread_id": str(uuid.uuid4())}}
    agent.invoke({"question": question}, st.session_state.config)

if "config" in st.session_state:
    snapshot = agent.get_state(st.session_state.config)
    state = snapshot.values
    if snapshot.next == ("approve",):
        st.code(state["sql"], language="sql")
        st.write(state["explanation"])
        yes, no = st.columns(2)
        if yes.button("Approve and run"):
            agent.invoke(Command(resume=True), st.session_state.config)
            st.rerun()
        if no.button("Reject"):
            agent.invoke(Command(resume=False), st.session_state.config)
            st.rerun()
    elif state.get("status") == "done":
        st.code(state["sql"], language="sql")
        st.dataframe(pd.DataFrame(state["rows"], columns=state["columns"]))
        if state["truncated"]:
            st.warning("Only the first 200 rows are shown.")
    elif state.get("status") == "rejected":
        st.info("Query rejected. Nothing was run.")
    elif state.get("status") == "failed":
        st.error(f"No valid query after 3 attempts: {state['error']}")
