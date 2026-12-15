import json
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


def plan_and_answer(question: str, ask) -> dict:
    """Break a complex question into at most 3 simple ones and answer each."""
    system = ('Split the question into 1 to 3 simple data questions about sales. '
              'Reply with JSON only: {"steps": [str]}.')
    steps = llm.ask_json(system, question).get("steps", [])[:3]
    return {"question": question, "steps": [{"question": s, **ask(s)} for s in steps]}
