"""Deterministic Pandas calculations. Every reported figure comes from here."""
import pandas as pd

REQUIRED = {"order_id", "order_date", "region", "quantity", "revenue"}


def load(path):
    df = pd.read_csv(path)
    missing = REQUIRED - set(df.columns)
    if missing:
        raise ValueError(f"Missing columns: {sorted(missing)}")
    return df


def profile(df):
    return {"row_count": len(df), "duplicate_rows": int(df.duplicated().sum()),
            "missing_cells": int(df.isna().sum().sum()),
            "negative_quantity_rows": int((df.quantity < 0).sum())}


def anomalies(df):
    """IQR rule (1.5 x IQR) on revenue, after removing exact duplicates."""
    d = df.drop_duplicates()
    q1, q3 = d.revenue.quantile([0.25, 0.75])
    low, high = q1 - 1.5 * (q3 - q1), q3 + 1.5 * (q3 - q1)
    return sorted(int(i) for i in d.order_id[(d.revenue < low) | (d.revenue > high)])


def kpis(df):
    """KPIs exclude duplicates and negative quantities. Outliers are flagged but kept."""
    d = df.drop_duplicates()
    d = d[d.quantity > 0]
    return {"total_revenue": round(float(d.revenue.sum()), 2), "order_count": int(d.order_id.nunique()),
            "average_order_value": round(float(d.revenue.sum() / d.order_id.nunique()), 2)}


def all_metrics(df):
    return {**profile(df), "anomaly_count": len(anomalies(df)), **kpis(df)}
