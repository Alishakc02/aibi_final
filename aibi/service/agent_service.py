import json
import re
from datetime import date, datetime

import duckdb
import httpx

from aibi.entity.metric import DATASET, METRICS, TERMS
from aibi.service import result_validator
from aibi.service.sql_service import run_sql
from aibi.util import llm
from aibi.setting import Settings
from aibi.util.context import allowed_region, request_id


def lineage() -> dict:
    source = "postgres" if Settings.DATA_SOURCE == "postgres" else f"csv:{Settings.CSV_PATH}"
    return {"dataset": DATASET["name"], "source": source, "region_limit": allowed_region.get(),
            "request_id": request_id.get(),
            "run_at": datetime.now().isoformat(timespec="seconds")}


def answer_with_sql(question: str) -> dict:
    system = (f"Write one DuckDB SELECT on table data. Columns: {DATASET['columns']}. "
              f"Metrics: {json.dumps(METRICS)}. average_order_value = SUM(amount)/COUNT(order_id). "
              f"Terms: {TERMS}. Today: {date.today()}. Alias the result columns as label and value. "
              'Reply with JSON only: {"sql": str}. If the data cannot answer it, use {"sql": null}.')
    try:
        sql = llm.ask_json(system, question).get("sql")
        rows = run_sql(sql) if sql else []
    except (httpx.HTTPError, duckdb.Error, ValueError, KeyError):
        return {"answer": "I could not answer that safely. Try rephrasing."}
    if not rows or all(v is None for v in rows[0].values()):
        return {"answer": "No data found."}
    answer = ", ".join(" ".join(f"{v}" for v in r.values()) for r in rows[:10])
    return {"answer": answer, "data_used": DATASET["name"], "query": sql, "rows": rows, "warnings": result_validator.check(rows),
            "explanation": "SQL written by the AI, checked as read-only. Please verify it matches your question.",
            "lineage": lineage()}


def rule_plan(question: str) -> list[str]:
    """Used when there is no AI key: spot what the question is about and ask the matching simple questions."""
    q = question.lower()
    steps = []
    if re.search(r"\bwhy\b|drop|decreas|declin|fell|increas|change", q):
        steps.append("why did revenue decrease")
    steps += [f"revenue by {dim}" for dim in ("region", "product", "customer") if dim in q]
    if re.search(r"month|trend|over time", q):
        steps.append("monthly revenue")
    if "average" in q:
        steps.append("average order value")
    if re.search(r"\borders?\b|how many", q):
        steps.append("number of orders")
    return (steps or [question])[:3]


def plan_and_answer(question: str, ask) -> dict:
    """Break a complex question into at most 3 simple ones and answer each."""
    planner, steps = "rules", []
    if Settings.LLM_API_KEY:
        system = ('Split the question into 1 to 3 simple data questions about sales. A question about why '
                  'revenue dropped or changed becomes the step "why did revenue decrease". '
                  'Reply with JSON only: {"steps": [str]}.')
        try:
            steps = [str(x) for x in llm.ask_json(system, question).get("steps", [])][:3]
            planner = "ai"
        except (httpx.HTTPError, ValueError, KeyError, AttributeError):
            steps = []  # AI unavailable: use the rules below instead of failing
    wants_why = "why did revenue decrease" in rule_plan(question)
    if steps and wants_why and not any(re.search(r"why|decreas|drop|chang", x.lower()) for x in steps):
        steps = ["why did revenue decrease"] + steps[:2]  # the AI left out the investigation step
    steps = steps or rule_plan(question)
    if planner == "rules" and Settings.LLM_API_KEY:
        planner = "rules (AI planner unavailable)"
    return {"question": question, "planner": planner, "steps": [{"question": s, **ask(s)} for s in steps]}
