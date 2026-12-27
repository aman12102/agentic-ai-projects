# Agentic AI Projects

| Project | Stack |
|---|---|
| [SQL Analyst Assistant](sql-analyst-agent/) | LangGraph, tool calling, SQLite, Streamlit |
| [Data Quality and Reporting Workflow](data-quality-agents/) | CrewAI, Pandas, ChromaDB |


## Skills shown
| Skill | Where |
|---|---|
| LangGraph agent, LangChain tools, tool calling, human-in-the-loop | `sql-analyst-agent/` |
| Read-only SQL guardrails | `sql-analyst-agent/database.py` |
| CrewAI multi-agent orchestration | `data-quality-agents/crew.py` |
| RAG with ChromaDB | `data-quality-agents/knowledge.py` |

## Setup
Python 3.13.

    python -m venv .venv && source .venv/bin/activate
    pip install -r requirements.txt

To use a real model, export the variables listed in `.env.example` (the code does not read `.env` files itself).

## Results (measured 24 Dec 2026)
| Check | Result |
|---|---|
| SQL agent tests | 20/20 passed |
| Unsafe queries blocked | 12/12 |
| Safe queries allowed | 4/4 |
| Data workflow tests | 8/8 passed |
| Injected outliers detected (synthetic data) | 10/10, 0 false alarms |
| Text-to-SQL accuracy with a real LLM | **Not yet measured** |
| Agent narrative quality with a real LLM | **Not yet measured** |

Tests use scripted stand-in models, so they check the workflow and safeguards, not model quality.
The outlier result is on synthetic data with large, deliberately injected outliers; real data will be harder.
