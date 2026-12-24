# Agentic SQL Analyst Assistant
Turns a business question into SQL, asks a person to approve it, then runs it read-only.

    question -> generate (tool call) -> validate -> approval -> execute -> result
                    ^__________ error (max 3 attempts) __________|

## Run (from this folder)
    streamlit run app.py
    python evaluate.py     # guardrail checks; accuracy too if a model is configured
    python -m pytest

## Safeguards
- Parser check: one SELECT-type statement on the three demo tables
- SQLite read-only connection and authorizer
- 200-row limit and 5-second query timeout
- Nothing runs without approval; a corrected query needs approval again

## Assumptions and limitations
- SQLite with synthetic, seeded data (100 customers, 6 products, 2,000 orders, year 2025)
- Revenue = quantity x unit_price, completed orders only
- Read-only does not mean correct: a valid query can still answer the wrong question
- Single-user demo: approval state is held in memory
- The full schema is sent to the model, which suits only small databases
