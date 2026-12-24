"""Synthetic sales data with known, injected problems, so detection can be measured."""
import numpy as np
import pandas as pd


def make_data(seed: int = 7):
    rng = np.random.default_rng(seed)
    n = 500
    df = pd.DataFrame({
        "order_id": np.arange(1, n + 1),
        "order_date": pd.to_datetime("2025-01-01") + pd.to_timedelta(rng.integers(0, 365, n), unit="D"),
        "region": rng.choice(["North", "South", "East", "West"], n),
        "quantity": rng.integers(1, 10, n),
        "revenue": rng.normal(5000, 900, n).round(2),
    })
    idx = rng.choice(n, 25, replace=False)
    outliers, missing, negative = idx[:10], idx[10:20], idx[20:]
    df.loc[outliers, "revenue"] = rng.uniform(20000, 40000, 10).round(2)
    df.loc[missing, "region"] = None
    df.loc[negative, "quantity"] = -1
    dupes = df.drop(index=idx).sample(8, random_state=seed)
    truth = {"outlier_ids": sorted(int(i) + 1 for i in outliers),
             "missing": 10, "negative": 5, "duplicates": 8}
    return pd.concat([df, dupes], ignore_index=True), truth


if __name__ == "__main__":
    make_data()[0].to_csv("sample_sales.csv", index=False)
