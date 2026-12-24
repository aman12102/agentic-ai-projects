"""CrewAI workflow: profiler -> anomaly detector -> narrative reporter."""
import json
import os

from crewai import LLM, Agent, Crew, Process, Task
from crewai.tools import tool

import analysis
import knowledge
import report


def build_crew(df, llm):
    @tool("profile_data")
    def profile_data() -> str:
        """Profile the dataset: rows, duplicates, missing cells, negative quantities."""
        return json.dumps(analysis.profile(df))

    @tool("detect_anomalies")
    def detect_anomalies() -> str:
        """List order ids with unusual revenue."""
        return json.dumps(analysis.anomalies(df))

    @tool("kpi_definitions")
    def kpi_definitions(query: str) -> str:
        """Retrieve KPI definitions relevant to the query."""
        return "\n".join(knowledge.retrieve(query))

    def agent(role, goal, tools):
        return Agent(role=role, goal=goal, backstory="Precise and factual analyst.", tools=tools,
                     llm=llm, max_iter=4, allow_delegation=False)

    profiler = agent("Data Profiler", "Summarise data quality", [profile_data])
    detector = agent("Anomaly Detector", "Find unusual records", [detect_anomalies])
    reporter = agent("Narrative Reporter", "Write a short business summary", [kpi_definitions])
    names = ", ".join("{%s}" % k for k in analysis.all_metrics(df))
    tasks = [
        Task(description="Use profile_data and describe the quality problems.",
             expected_output="Short list of problems", agent=profiler),
        Task(description="Use detect_anomalies and describe what was flagged.",
             expected_output="Short description", agent=detector),
        Task(description="Look up KPI definitions, then write a summary of at most five sentences. "
                         "NEVER type digits. For every figure write one of these placeholders: " + names,
             expected_output="Summary using placeholders only", agent=reporter),
    ]
    # inputs are never passed to kickoff, so CrewAI leaves the {placeholders} untouched
    return Crew(agents=[profiler, detector, reporter], tasks=tasks, process=Process.sequential)


def run(df, llm=None):
    """Returns (summary, source). Falls back to a fixed template if the draft fails verification."""
    metrics = analysis.all_metrics(df)
    if llm is None and os.getenv("LLM_API_KEY") and os.getenv("LLM_MODEL"):
        llm = LLM(model=os.environ["LLM_MODEL"], api_key=os.environ["LLM_API_KEY"],
                  base_url=os.getenv("LLM_BASE_URL") or None, temperature=0)
    if llm is None:
        return report.render(report.TEMPLATE, metrics), "template (no model configured)"
    draft = build_crew(df, llm).kickoff().raw
    try:
        return report.render(draft, metrics), "agents, figures verified"
    except ValueError as e:
        return report.render(report.TEMPLATE, metrics), f"template (draft rejected: {e})"
