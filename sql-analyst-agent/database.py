"""Demo database (synthetic, seeded) and guarded read-only access."""
import random
import sqlite3
import time
from datetime import date, timedelta

import sqlglot
from sqlglot import exp

ALLOWED_TABLES = {"customers", "products", "orders"}
MAX_ROWS = 200


def build_demo_db(path: str, seed: int = 42) -> str:
    rng = random.Random(seed)
    con = sqlite3.connect(path)
    con.executescript("""
    DROP TABLE IF EXISTS orders; DROP TABLE IF EXISTS customers; DROP TABLE IF EXISTS products;
    CREATE TABLE customers(customer_id INTEGER PRIMARY KEY, name TEXT, region TEXT);
    CREATE TABLE products(product_id INTEGER PRIMARY KEY, product_name TEXT, category TEXT, unit_price REAL);
    CREATE TABLE orders(order_id INTEGER PRIMARY KEY, customer_id INTEGER REFERENCES customers,
        product_id INTEGER REFERENCES products, quantity INTEGER, order_date TEXT, status TEXT);
    """)
    regions = ["North", "South", "East", "West"]
    con.executemany("INSERT INTO customers VALUES(?,?,?)",
                    [(i, f"Customer {i}", rng.choice(regions)) for i in range(1, 101)])
    products = [("Laptop", "Electronics", 55000), ("Phone", "Electronics", 20000),
                ("Desk", "Furniture", 8000), ("Chair", "Furniture", 4500),
                ("Notebook", "Stationery", 60), ("Pen Set", "Stationery", 250)]
    con.executemany("INSERT INTO products VALUES(?,?,?,?)",
                    [(i, *p) for i, p in enumerate(products, 1)])
    con.executemany("INSERT INTO orders VALUES(?,?,?,?,?,?)", [
        (i, rng.randint(1, 100), rng.randint(1, 6), rng.randint(1, 5),
         (date(2025, 1, 1) + timedelta(rng.randrange(365))).isoformat(),
         rng.choices(["completed", "cancelled", "returned"], [90, 6, 4])[0])
        for i in range(1, 2001)])
    con.commit()
    con.close()
    return path


def validate_sql(sql: str) -> str:
    """Return the SQL if it is one read-only query on allowed tables, else raise ValueError."""
    try:
        statements = [s for s in sqlglot.parse(sql, read="sqlite") if s is not None]
    except sqlglot.errors.SqlglotError as e:
        raise ValueError(f"Could not parse SQL: {e}")
    if len(statements) != 1:
        raise ValueError("Exactly one statement is allowed.")
    tree = statements[0]
    if not isinstance(tree, (exp.Select, exp.Union, exp.Intersect, exp.Except)):
        raise ValueError("Only SELECT queries are allowed.")
    ctes = {c.alias_or_name.lower() for c in tree.find_all(exp.CTE)}
    for table in tree.find_all(exp.Table):
        if table.name.lower() not in ALLOWED_TABLES | ctes:
            raise ValueError(f"Table not allowed: {table.name}")
    return sql.strip().rstrip(";")


def _authorizer(action, arg1, arg2, db, trigger):
    allowed = {sqlite3.SQLITE_SELECT, sqlite3.SQLITE_READ, sqlite3.SQLITE_FUNCTION,
               sqlite3.SQLITE_RECURSIVE}
    if action not in allowed:
        return sqlite3.SQLITE_DENY
    if action == sqlite3.SQLITE_FUNCTION and (arg2 or "").lower() == "load_extension":
        return sqlite3.SQLITE_DENY
    return sqlite3.SQLITE_OK


def run_query(path: str, sql: str, timeout_s: float = 5.0):
    """Validate, then execute on a read-only connection. Returns (columns, rows, truncated)."""
    sql = validate_sql(sql)
    con = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
    try:
        con.set_authorizer(_authorizer)
        deadline = time.monotonic() + timeout_s
        con.set_progress_handler(lambda: time.monotonic() > deadline, 1000)
        cur = con.execute(sql)
        rows = cur.fetchmany(MAX_ROWS + 1)
        return [d[0] for d in cur.description], rows[:MAX_ROWS], len(rows) > MAX_ROWS
    finally:
        con.close()


def schema_text(path: str) -> str:
    con = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
    try:
        return "\n".join(r[0] for r in con.execute("SELECT sql FROM sqlite_master WHERE type='table'"))
    finally:
        con.close()
