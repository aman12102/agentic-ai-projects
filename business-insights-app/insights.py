"""Schema validation, data checks, KPIs and trends. All figures are computed here."""
import pandas as pd

REQUIRED = ["order_id", "date", "category", "region", "revenue"]


def clean(raw: pd.DataFrame):
    """Return (clean_data, checks). Raise ValueError if the file cannot be used."""
    missing = [c for c in REQUIRED if c not in raw.columns]
    if missing:
        raise ValueError(f"Missing columns: {', '.join(missing)}")
    checks = {"rows_in_file": len(raw), "duplicate_rows": int(raw.duplicated().sum())}
    df = raw.drop_duplicates().copy()
    df["date"] = pd.to_datetime(df["date"], format="%Y-%m-%d", errors="coerce")
    df["revenue"] = pd.to_numeric(df["revenue"], errors="coerce")
    df.loc[df["revenue"].isin([float("inf"), float("-inf")]), "revenue"] = None
    bad = df[REQUIRED].isna().any(axis=1) | (df["revenue"] < 0)
    checks["rows_excluded"] = int(bad.sum())
    df = df[~bad]
    if df.empty:
        raise ValueError("No valid rows left after checks.")
    checks["rows_used"] = len(df)
    return df, checks


def monthly(df):
    """Revenue per calendar month; months without orders show as zero."""
    return df.set_index("date")["revenue"].resample("MS").sum()


def breakdown(df, column):
    return df.groupby(column)["revenue"].sum().sort_values(ascending=False)


def metrics(df) -> dict:
    """Named, preformatted values that a narrative is allowed to cite."""
    m = monthly(df)
    cat, reg = breakdown(df, "category"), breakdown(df, "region")
    total = df["revenue"].sum()
    orders = df["order_id"].nunique()
    out = {
        "total_revenue": f"{total:,.2f}",
        "order_count": f"{orders:,}",
        "average_order_value": f"{total / orders:,.2f}",
        "top_category": str(cat.index[0]),
        "top_category_share": f"{cat.iloc[0] / total if total else 0:.1%}",
        "top_region": str(reg.index[0]),
        "best_month": m.idxmax().strftime("%B %Y"),
        "latest_month": m.index[-1].strftime("%B %Y"),
        "latest_month_revenue": f"{m.iloc[-1]:,.2f}",
    }
    if len(m) > 1 and m.iloc[-2] > 0:
        out["latest_month_change"] = f"{m.iloc[-1] / m.iloc[-2] - 1:+.1%}"
    return out
