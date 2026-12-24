"""Generative AI summary with a prompt template and verification."""
import json
import os
import re

PROMPT = """You write for business managers.
Business context: {context}
Available metrics (name: value):
{metrics}

Return JSON only: {{"summary": "3 to 4 sentences", "questions": ["3 follow-up questions"]}}
Rules: never type digits, names of categories, regions or months. Write a placeholder such as
{{total_revenue}} instead. Use only the metric names listed. Do not guess causes."""


def build_prompt(context: str, metrics: dict) -> str:
    listing = "\n".join(f"{k}: {v}" for k, v in metrics.items())
    return PROMPT.format(context=context or "Not provided.", metrics=listing)


def fill(text: str, metrics: dict) -> str:
    names = re.findall(r"\{(\w+)\}", text)
    unknown = set(names) - set(metrics)
    if unknown:
        raise ValueError(f"unknown metrics {sorted(unknown)}")
    if re.search(r"\d", re.sub(r"\{\w+\}", "", text)):
        raise ValueError("draft typed its own number")
    return re.sub(r"\{(\w+)\}", lambda m: metrics[m.group(1)], text)


def verify(reply: str, metrics: dict):
    """Parse and check the model reply. Raise ValueError if anything is off."""
    reply = re.sub(r"^```(?:json)?|```$", "", reply.strip()).strip()
    data = json.loads(reply)
    if not isinstance(data, dict):
        raise ValueError("reply is not a JSON object")
    summary, questions = data.get("summary"), data.get("questions")
    if not isinstance(summary, str) or not isinstance(questions, list) or not all(
            isinstance(q, str) for q in questions):
        raise ValueError("reply has the wrong structure")
    if not re.search(r"\{\w+\}", summary):
        raise ValueError("summary cites no metrics")
    return fill(summary, metrics), [fill(q, metrics) for q in questions]


def fallback(metrics: dict):
    summary = fill("Total revenue was {total_revenue} from {order_count} orders, an average of "
                   "{average_order_value}. {top_category} was the largest category at {top_category_share} "
                   "of revenue, {top_region} was the leading region and {best_month} was the best month.", metrics)
    return summary, ["Which products drive the leading category?", "How do regions differ by category?",
                     "Is the monthly pattern seasonal?"]


def call_model(prompt: str) -> str:
    from openai import OpenAI
    client = OpenAI(api_key=os.environ["LLM_API_KEY"], base_url=os.getenv("LLM_BASE_URL") or None)
    res = client.chat.completions.create(model=os.environ["LLM_MODEL"], temperature=0,
                                         messages=[{"role": "user", "content": prompt}])
    return res.choices[0].message.content or ""


def narrate(metrics: dict, context: str = "", model=None):
    """Return (summary, questions, source)."""
    if model is None and os.getenv("LLM_API_KEY") and os.getenv("LLM_MODEL"):
        model = call_model
    if model is None:
        return (*fallback(metrics), "template (no model configured)")
    try:
        return (*verify(model(build_prompt(context, metrics)), metrics), "AI, placeholders verified")
    except Exception as e:  # bad reply or API failure: never show unverified text
        return (*fallback(metrics), f"template (AI reply not used: {type(e).__name__})")
