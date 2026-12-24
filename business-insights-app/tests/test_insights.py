import json

import pandas as pd
import pytest

from insights import clean, metrics
from make_data import make_data
from narrative import narrate


def test_checks_on_sample():
    _, checks = clean(make_data())
    assert checks == {"rows_in_file": 605, "duplicate_rows": 5, "rows_excluded": 12, "rows_used": 588}


def test_metrics_by_hand():
    df, _ = clean(pd.DataFrame({
        "order_id": [1, 2, 3], "date": ["2025-01-05", "2025-02-01", "2025-02-09"],
        "category": ["A", "B", "B"], "region": ["N", "N", "S"], "revenue": [100, 50, 100]}))
    m = metrics(df)
    assert m["total_revenue"] == "250.00" and m["average_order_value"] == "83.33"
    assert m["top_category"] == "B" and m["latest_month_change"] == "+50.0%"


def test_missing_column():
    with pytest.raises(ValueError, match="revenue"):
        clean(make_data().drop(columns="revenue"))


def reply(summary):
    return lambda prompt: json.dumps({"summary": summary, "questions": ["Why {top_region}?"]})


def test_good_reply_is_filled():
    m = metrics(clean(make_data())[0])
    summary, _, source = narrate(m, model=reply("Revenue was {total_revenue}."))
    assert source.startswith("AI") and m["total_revenue"] in summary


@pytest.mark.parametrize("model", [
    reply("Revenue was 5000."), reply("Margin was {margin}."), reply("All good."),
    lambda p: "not json", lambda p: "[]"])
def test_bad_reply_falls_back(model):
    assert narrate(metrics(clean(make_data())[0]), model=model)[2].startswith("template")
