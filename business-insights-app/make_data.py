"""Synthetic, seeded sales sample with a few missing values and duplicate rows."""
import numpy as np
import pandas as pd


def make_data(seed: int = 11) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    n = 600
    df = pd.DataFrame({
        "order_id": np.arange(1, n + 1),
        "date": (pd.to_datetime("2025-01-01") + pd.to_timedelta(rng.integers(0, 365, n), unit="D")).strftime("%Y-%m-%d"),
        "category": rng.choice(["Electronics", "Furniture", "Stationery"], n, p=[0.3, 0.3, 0.4]),
        "region": rng.choice(["North", "South", "East", "West"], n),
        "revenue": rng.gamma(4, 1200, n).round(2),
    })
    df.loc[rng.choice(n, 12, replace=False), "revenue"] = np.nan
    return pd.concat([df, df.sample(5, random_state=seed)], ignore_index=True)


if __name__ == "__main__":
    make_data().to_csv("sample_sales.csv", index=False)
