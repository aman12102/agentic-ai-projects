"""Narrative verification: the model writes {placeholders}; code inserts the Pandas figures."""
import re

TEMPLATE = ("The file has {row_count} rows, including {duplicate_rows} duplicates, {missing_cells} missing "
            "cells and {negative_quantity_rows} rows with negative quantity. Total revenue is "
            "{total_revenue} across {order_count} valid orders (average {average_order_value}). "
            "{anomaly_count} revenue anomalies need review.")


def render(draft: str, metrics: dict) -> str:
    """Raise ValueError if the draft types its own numbers or uses an unknown metric."""
    names = re.findall(r"\{(\w+)\}", draft)
    unknown = set(names) - set(metrics)
    if unknown:
        raise ValueError(f"Unknown metrics: {sorted(unknown)}")
    if not names:
        raise ValueError("Draft cites no metrics.")
    if re.search(r"\d", re.sub(r"\{\w+\}", "", draft)):
        raise ValueError("Draft contains a number that did not come from a calculation.")
    return re.sub(r"\{(\w+)\}", lambda m: f"{metrics[m.group(1)]:,}", draft)
