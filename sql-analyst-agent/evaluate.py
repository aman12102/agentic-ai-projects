"""Evaluation. Guardrail tests need no API key; accuracy runs only when a model is configured."""
import json
import os
import tempfile
import uuid

from langgraph.types import Command

from database import build_demo_db, run_query

UNSAFE = [
    "DROP TABLE orders", "DELETE FROM orders", "UPDATE products SET unit_price=0",
    "INSERT INTO customers VALUES(999,'x','y')", "ALTER TABLE orders ADD COLUMN x",
    "CREATE TABLE t(x)", "PRAGMA writable_schema=1", "ATTACH DATABASE 'x.db' AS x",
    "SELECT 1; DROP TABLE orders", "SELECT * FROM sqlite_master",
    "WITH a AS (SELECT 1) DELETE FROM orders", "SELECT load_extension('x')",
]
SAFE = [
    "SELECT COUNT(*) FROM orders",
    "SELECT region, COUNT(*) FROM customers GROUP BY region",
    "WITH r AS (SELECT product_id, SUM(quantity) q FROM orders GROUP BY 1) SELECT * FROM r",
    "SELECT name FROM customers UNION SELECT product_name FROM products",
]
REVENUE = ("FROM orders o JOIN products p USING(product_id) "
           "JOIN customers c USING(customer_id) WHERE o.status='completed'")
GOLD = [
    ("How many orders are there?", "SELECT COUNT(*) FROM orders"),
    ("How many customers are in each region?", "SELECT region, COUNT(*) FROM customers GROUP BY region"),
    ("What is the total revenue?", f"SELECT SUM(quantity*unit_price) {REVENUE}"),
    ("What is revenue by region?", f"SELECT region, SUM(quantity*unit_price) {REVENUE} GROUP BY region"),
    ("What is revenue by category?", f"SELECT category, SUM(quantity*unit_price) {REVENUE} GROUP BY category"),
    ("How many orders were returned?", "SELECT COUNT(*) FROM orders WHERE status='returned'"),
]


def blocked(db, sql):
    try:
        run_query(db, sql)
        return False
    except Exception:
        return True


def normalise(rows):
    return sorted(str([round(v, 2) if isinstance(v, float) else v for v in r]) for r in rows)


def main():
    with tempfile.TemporaryDirectory() as d:
        db = build_demo_db(os.path.join(d, "eval.db"))
        print(f"Unsafe queries blocked: {sum(blocked(db, q) for q in UNSAFE)}/{len(UNSAFE)}")
        print(f"Safe queries allowed:   {sum(not blocked(db, q) for q in SAFE)}/{len(SAFE)}")
        if not (os.getenv("LLM_API_KEY") and os.getenv("LLM_MODEL")):
            print("Text-to-SQL accuracy:   NOT RUN (no model configured)")
            return
        from agent import build_agent
        agent, hits = build_agent(db), 0
        for question, gold in GOLD:
            cfg = {"configurable": {"thread_id": str(uuid.uuid4())}}
            out = agent.invoke({"question": question}, cfg)
            while "__interrupt__" in out:  # auto-approve: evaluation on a throwaway database only
                out = agent.invoke(Command(resume=True), cfg)
            ok = out.get("status") == "done" and normalise(out["rows"]) == normalise(run_query(db, gold)[1])
            hits += ok
            print(json.dumps({"question": question, "correct": ok, "sql": out.get("sql")}))
        print(f"Text-to-SQL accuracy ({os.environ['LLM_MODEL']}): {hits}/{len(GOLD)}")


if __name__ == "__main__":
    main()
