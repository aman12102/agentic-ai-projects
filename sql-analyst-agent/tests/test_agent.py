import sqlite3

import pytest
from langchain_core.messages import AIMessage
from langgraph.types import Command

from agent import build_agent
from database import build_demo_db, run_query
from evaluate import SAFE, UNSAFE


class ScriptedModel:
    """Stands in for an LLM so the graph can be tested without an API key."""
    def __init__(self, *sqls):
        self.sqls, self.prompts = list(sqls), []

    def bind_tools(self, tools):
        return self

    def invoke(self, messages):
        self.prompts.append(messages[-1].content)
        return AIMessage(content="", tool_calls=[{
            "name": "submit_sql", "id": "1",
            "args": {"sql": self.sqls.pop(0), "explanation": "scripted"}}])


@pytest.fixture
def db(tmp_path):
    return build_demo_db(str(tmp_path / "t.db"))


CFG = {"configurable": {"thread_id": "t"}}


@pytest.mark.parametrize("sql", UNSAFE)
def test_unsafe_blocked(db, sql):
    with pytest.raises((ValueError, sqlite3.DatabaseError)): 
        run_query(db, sql)
    assert run_query(db, "SELECT COUNT(*) FROM orders")[1][0][0] == 2000


@pytest.mark.parametrize("sql", SAFE)
def test_safe_allowed(db, sql):
    assert run_query(db, sql)[1]


def test_waits_for_approval_then_runs(db):
    agent = build_agent(db, ScriptedModel("SELECT COUNT(*) FROM orders"))
    out = agent.invoke({"question": "count"}, CFG)
    assert "__interrupt__" in out and "rows" not in out
    assert agent.invoke(Command(resume=True), CFG)["rows"] == [[2000]]


def test_reject_runs_nothing(db):
    agent = build_agent(db, ScriptedModel("SELECT COUNT(*) FROM orders"))
    agent.invoke({"question": "count"}, CFG)
    out = agent.invoke(Command(resume=False), CFG)
    assert out["status"] == "rejected" and "rows" not in out


def test_self_correction_needs_new_approval(db):
    model = ScriptedModel("SELECT nope FROM orders", "SELECT COUNT(*) FROM orders")
    agent = build_agent(db, model)
    agent.invoke({"question": "count"}, CFG)
    out = agent.invoke(Command(resume=True), CFG)
    assert "__interrupt__" in out
    assert "no such column" in model.prompts[1]
    assert agent.invoke(Command(resume=True), CFG)["status"] == "done"


def test_gives_up_after_three_attempts(db):
    agent = build_agent(db, ScriptedModel(*["DROP TABLE orders"] * 3))
    out = agent.invoke({"question": "x"}, CFG)
    assert out["status"] == "failed" and out["attempts"] == 3
