import json
from datetime import date

from aibi.entity.metric import DATASET, METRICS, TERMS
from aibi.entity.query import QueryRequest
from aibi.service.query_service import QueryService
from aibi.setting import Settings
from aibi.util import llm


class AnalystService:
    def plan(self, question: str) -> dict:
        if Settings.LLM_API_KEY:
            system = (f"Dataset: {json.dumps(DATASET)}. Metrics: {list(METRICS)}. Terms: {TERMS}. "
                      f"Today: {date.today()}. Reply with JSON only: "
                      '{"metric_name": str, "group_by": str|null, "date_part": "day"|"month"|"year"|null, '
                      '"filters": {column: value}, "month": "YYYY-MM"|null}. '
                      'If it cannot be answered, reply {"metric_name": null}.')
            return llm.ask_json(system, question)
        # offline fallback: keyword matching
        q = question.lower()
        for word, meaning in TERMS.items():
            q = q.replace(word, meaning)
        name = "average_order_value" if "average" in q else "orders" if "order" in q else "revenue" if "revenue" in q else None
        group = next((c for c in ("region", "product", "customer") if c in q), None)
        month = date.today().strftime("%Y-%m") if "this month" in q else None
        if "monthly" in q or "by month" in q:
            return {"metric_name": name, "group_by": "order_date", "date_part": "month"}
        return {"metric_name": name, "group_by": group, "month": month}

    def ask(self, question: str) -> dict:
        p = self.plan(question)
        name = p.get("metric_name")
        if name not in METRICS:
            return {"answer": "I cannot answer that from the available metrics."}
        req = QueryRequest(**METRICS[name], group_by=p.get("group_by"), date_part=p.get("date_part"),
                           filters=p.get("filters") or {}, month=p.get("month"))
        rows = QueryService().run(req)
        empty = not rows or all(r["value"] is None for r in rows)
        answer = "No data found." if empty else ", ".join(
            f"{r.get('label', name)}: {round(r['value'], 2)}" for r in rows)
        return {"answer": answer, "data_used": DATASET["name"], "metric_used": name,
                "query": req.model_dump(), "rows": rows,
                "explanation": f"{req.aggregation}({req.metric}) from {req.source}"
                               + (f" for {req.month}" if req.month else "")}
