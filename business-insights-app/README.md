# AI-Assisted Business Insights and Narrative Reporting
A Streamlit app that checks a sales CSV, calculates KPIs and trends, and writes a verified summary.

## Run (from this folder)
    streamlit run app.py
    python -m pytest

`sample_sales.csv` is synthetic. Install dependencies from the root `requirements.txt`.
To enable the AI summary, export the variables in the root `.env.example`.

## How AI statements stay grounded
The prompt asks the model to cite metrics as placeholders; code inserts the calculated values.
Replies with typed digits, unknown metrics or a wrong structure are replaced by a template.

## Results (24 Dec 2026)
- 9/9 tests passed, using scripted model replies
- Sample: 605 rows, 5 duplicates removed, 12 rows excluded, 588 used
- Output with a real language model: **not yet measured**

## Assumptions and limitations
- Required columns: order_id, date (YYYY-MM-DD), category, region, revenue
- One row per order; rows with missing or invalid values, or negative revenue, are excluded
- Months without orders count as zero; the latest month may be incomplete
- Checks do not catch wrong wording, such as numbers spelled as words or unsupported causes
- Business context and category or region names are sent to the model; raw rows are not
