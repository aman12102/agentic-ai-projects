import pytest
from crewai import BaseLLM

import analysis
import crew
import knowledge
import report
from make_data import make_data


class ScriptedLLM(BaseLLM):
    """Returns fixed final answers, to test the crew wiring without an API key."""
    answer: str = ""

    def call(self, messages, *args, **kwargs):
        return f"Thought: done\nFinal Answer: {self.answer}"

    def supports_function_calling(self):
        return False


def test_counts_match_injected_problems():
    df, truth = make_data()
    p = analysis.profile(df)
    assert (p["duplicate_rows"], p["missing_cells"], p["negative_quantity_rows"]) == (
        truth["duplicates"], truth["missing"], truth["negative"])
    assert set(truth["outlier_ids"]) <= set(analysis.anomalies(df))


@pytest.mark.parametrize("draft", ["Revenue is 999.", "Growth {growth}.", "All good."])
def test_bad_drafts_rejected(draft):
    with pytest.raises(ValueError):
        report.render(draft, {"total_revenue": 1})


def test_retrieval():
    assert "Average order value" in knowledge.retrieve("average order value", 1)[0]


@pytest.mark.parametrize("answer,source", [
    ("Revenue was {total_revenue}.", "agents, figures verified"),
    ("Revenue was 12345.", "template (draft rejected"),
])
def test_crew_end_to_end(answer, source):
    df, _ = make_data()
    summary, got = crew.run(df, ScriptedLLM(model="scripted", answer=answer))
    assert got.startswith(source)
    assert f"{analysis.kpis(df)['total_revenue']:,}" in summary


def test_schema_check(tmp_path):
    f = tmp_path / "x.csv"
    f.write_text("a,b\n1,2\n")
    with pytest.raises(ValueError):
        analysis.load(f)
