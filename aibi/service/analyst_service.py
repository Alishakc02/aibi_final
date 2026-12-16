import json
import re
from datetime import date, timedelta

from aibi.entity.metric import DATASET, METRICS, TERMS
from aibi.entity.query import QueryRequest
from aibi.service import agent_service, investigation_agent, result_validator, semantic_service
from aibi.service.data_service import DataService, get_source
from aibi.service.query_service import QueryService
from aibi.setting import Settings
from aibi.util import llm


NEEDS_AI = {"answer": "I cannot answer that from the defined metrics. Free-form questions need an AI key (LLM_API_KEY in .env)."}
CANNOT = {"answer": "I cannot answer that from the available metrics."}
# words that do not change the meaning of a question; anything else unknown means refuse
FILLER = {"what", "was", "is", "are", "were", "the", "total", "show", "me", "of", "in", "for", "how",
          "many", "did", "we", "have", "get", "give", "our", "number"}
PHRASES = {"average order value": "average_order_value", "revenue": "revenue", "orders": "orders"}
DIMENSIONS = ("region", "product", "customer")


def today() -> date:
    return date.today()


def normalize(question: str) -> str:
    q = " ".join(re.findall(r"[a-z0-9_]+", question.lower()))
    for word, meaning in TERMS.items():
        q = re.sub(rf"\b{word}(s?)\b", rf"{meaning}\1", q)
    return q


def parse(question: str) -> dict:
    """Offline parser. Returns metric_name None unless every word is understood."""
    refuse = {"metric_name": None}
    q = normalize(question)

    def take(pattern: str) -> bool:
        nonlocal q
        q, n = re.subn(rf"\b(?:{pattern})\b", " ", q, count=1)
        return n > 0

    found = [name for phrase, name in PHRASES.items() if take(phrase)]
    if len(found) != 1:
        return refuse
    plan = {"metric_name": found[0], "filters": {}}

    this_month, last_month = take("this month"), take("last month")
    if this_month and last_month:
        return refuse
    if this_month or last_month:
        day = today() if this_month else today().replace(day=1) - timedelta(days=1)
        plan["month"] = day.strftime("%Y-%m")

    if take("monthly|by month"):
        plan.update(group_by="order_date", date_part="month")
    for column in DIMENSIONS:
        if take(f"by {column}"):
            if "group_by" in plan:
                return refuse
            plan["group_by"] = column

    df = DataService(get_source("csv")).load_data()
    for column in DIMENSIONS:
        for value in df[column].drop_nulls().unique().to_list():
            if take(re.escape(str(value).lower())):
                if column in plan["filters"]:
                    return refuse
                plan["filters"][column] = value

    return plan if set(q.split()) <= FILLER else refuse


def explain(direction: str) -> dict:
    r = investigation_agent.investigate()
    if "change" not in r:
        return {"answer": r["message"]}
    change = r["change"]
    actual = "increased" if change > 0 else "decreased" if change < 0 else "did not change"
    answer = f"Revenue {actual}" + (f" by {abs(change)}" if change else "") + f" from {r['from'][:7]} to {r['to'][:7]}."
    if change:
        parts = ", ".join(f"{k}: {v:+}" for k, v in r["change_by_region"].items())
        answer += f" Change by region: {parts}."
        answer += " " + " ".join(r["findings"])
    return {"answer": answer, "metric_used": "revenue", "explanation": r["note"]}


class AnalystService:
    def plan(self, question: str) -> dict:
        if Settings.LLM_API_KEY:
            system = (f"Dataset: {json.dumps(DATASET)}. Metrics: {list(METRICS)}. Terms: {TERMS}. "
                      f"Today: {date.today()}. Reply with JSON only: "
                      '{"metric_name": str, "group_by": str|null, "date_part": "day"|"month"|"year"|null, '
                      '"filters": {column: value}, "month": "YYYY-MM"|null}. '
                      'If it cannot be answered, reply {"metric_name": null}.')
            return llm.ask_json(system, question)
        return parse(question)

    def ask(self, question: str) -> dict:
        why = re.fullmatch(r"why (?:did|has) (?:the |our |total )?revenue (decrease|drop|fall|increase|rise|change)d?",
                           normalize(question))
        if why:
            return explain(why.group(1))
        if normalize(question).startswith("why "):
            return CANNOT
        p = self.plan(question)
        name = p.get("metric_name")
        if name not in METRICS:
            return agent_service.answer_with_sql(question) if Settings.LLM_API_KEY else NEEDS_AI
        req = QueryRequest(**semantic_service.metric_fields(name), group_by=p.get("group_by"), date_part=p.get("date_part"),
                           filters=p.get("filters") or {}, month=p.get("month"))
        rows = QueryService().run(req)
        empty = not rows or all(r["value"] is None for r in rows)
        answer = "No data found." if empty else ", ".join(
            f"{r.get('label', name)}: {round(r['value'], 2)}" for r in rows)
        return {"answer": answer, "data_used": DATASET["name"], "metric_used": name,
                "query": req.model_dump(), "rows": rows, "warnings": result_validator.check(rows), "lineage": agent_service.lineage(),
                "explanation": f"{METRICS[name]['formula']} from {req.source}"
                               + (f" for {req.month}" if req.month else "")}
