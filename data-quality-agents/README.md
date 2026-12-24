# Multi-Agent Data Quality and Reporting Workflow
Three CrewAI agents (profiler, anomaly detector, reporter) work in sequence on a CSV.

## Run (from this folder)
    python main.py                    # synthetic sample
    python main.py sample_sales.csv   # your own file with the same columns
    python -m pytest

Without a model configured, `main.py` skips the agents and prints a template summary.

## How figures stay accurate
All numbers are computed in Pandas. The reporter writes placeholders such as `{total_revenue}`,
and code fills them in. A draft containing digits or unknown placeholders is replaced by a fixed template.

## Sample output (no model; synthetic data)
    The file has 508 rows, including 8 duplicates, 10 missing cells and 5 rows with negative quantity.
    Total revenue is 2,744,952.64 across 495 valid orders (average 5,545.36). 10 revenue anomalies need review.

## Assumptions and limitations
- Required columns: order_id, order_date, region, quantity, revenue
- KPIs drop exact duplicates and negative quantities; outliers are flagged but kept
- Anomaly rule: 1.5 x IQR on revenue
- Verification covers digits, not wording: numbers spelled as words, or claims like "revenue rose", are not checked
- Retrieval uses a simple word-hashing embedding over five definitions, not a semantic model
- The end-to-end test uses scripted final answers, so live tool calling by agents is untested
