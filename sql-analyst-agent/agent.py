"""LangGraph agent: generate (tool call) -> validate -> human approval -> execute, with retries."""
import os
from typing import TypedDict

from langchain_core.messages import HumanMessage, SystemMessage
from langchain_core.tools import tool
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import interrupt

from database import run_query, schema_text, validate_sql

MAX_ATTEMPTS = 3


@tool
def submit_sql(sql: str, explanation: str) -> str:
    """Submit one SQLite SELECT query that answers the question, with a short explanation."""
    return sql


class State(TypedDict, total=False):
    question: str
    sql: str
    explanation: str
    error: str
    attempts: int
    columns: list
    rows: list
    truncated: bool
    status: str


def default_model():
    from langchain_openai import ChatOpenAI
    return ChatOpenAI(model=os.environ["LLM_MODEL"], api_key=os.environ["LLM_API_KEY"],
                      base_url=os.getenv("LLM_BASE_URL") or None, temperature=0)


def build_agent(db_path: str, model=None):
    llm = (model or default_model()).bind_tools([submit_sql])

    def generate(state: State):
        system = ("You are a careful SQL analyst. Call submit_sql with one SQLite SELECT query. "
                  "Revenue means quantity * unit_price for completed orders only.\n"
                  f"Schema:\n{schema_text(db_path)}")
        user = f"Question: {state['question']}"
        if state.get("error"):
            user += f"\nYour previous query:\n{state.get('sql')}\nfailed: {state['error']}\nFix it."
        reply = llm.invoke([SystemMessage(system), HumanMessage(user)])
        attempts = state.get("attempts", 0) + 1
        if not reply.tool_calls:
            return {"sql": "", "error": "The model did not call submit_sql.", "attempts": attempts}
        args = reply.tool_calls[0]["args"]
        return {"sql": args.get("sql", ""), "explanation": args.get("explanation", ""),
                "error": "", "attempts": attempts}

    def validate(state: State):
        if state.get("error"):
            return {}
        try:
            validate_sql(state["sql"])
            return {"error": ""}
        except ValueError as e:
            return {"error": str(e)}

    def approve(state: State):
        ok = interrupt({"sql": state["sql"], "explanation": state["explanation"]})
        return {"status": "approved" if ok is True else "rejected"}

    def execute(state: State):
        try:
            columns, rows, truncated = run_query(db_path, state["sql"])
            return {"columns": columns, "rows": [list(r) for r in rows],
                    "truncated": truncated, "status": "done", "error": ""}
        except Exception as e:  # fed back to the model for self-correction
            return {"error": str(e)}

    def fail(state: State):
        return {"status": "failed"}

    def retry_or_fail(state: State):
        return "generate" if state["attempts"] < MAX_ATTEMPTS else "fail"

    g = StateGraph(State)
    for name, fn in [("generate", generate), ("validate", validate), ("approve", approve),
                     ("execute", execute), ("fail", fail)]:
        g.add_node(name, fn)
    g.add_edge(START, "generate")
    g.add_edge("generate", "validate")
    g.add_conditional_edges("validate", lambda s: retry_or_fail(s) if s["error"] else "approve",
                            ["generate", "approve", "fail"])
    g.add_conditional_edges("approve", lambda s: "execute" if s["status"] == "approved" else END,
                            ["execute", END])
    g.add_conditional_edges("execute", lambda s: retry_or_fail(s) if s["error"] else END,
                            ["generate", "fail", END])
    g.add_edge("fail", END)
    return g.compile(checkpointer=InMemorySaver())
