from statistics import mean, pstdev

from aibi.entity.query import QueryRequest
from aibi.service.query_service import QueryService


def monthly() -> list[dict]:
    return QueryService().run(QueryRequest(group_by="order_date", date_part="month"))


def investigate() -> dict:
    rows = monthly()
    if len(rows) < 2:
        return {"message": "Not enough data"}
    prev, last = rows[-2], rows[-1]

    def by_region(row):
        month = str(row["label"])[:7]
        return {r["label"]: r["value"] for r in QueryService().run(QueryRequest(group_by="region", month=month))}

    a, b = by_region(prev), by_region(last)
    changes = sorted(((k, b.get(k, 0) - a.get(k, 0)) for k in a.keys() | b.keys()), key=lambda x: x[1])
    return {"from": str(prev["label"]), "to": str(last["label"]), "change": last["value"] - prev["value"],
            "change_by_region": dict(changes), "note": "Latest month may be incomplete. Shows contribution, not proven cause."}


def anomalies(threshold: float = 1.5) -> list[dict]:
    rows = monthly()
    values = [r["value"] for r in rows]
    if len(values) < 3 or pstdev(values) == 0:
        return []
    return [r for r in rows if abs(r["value"] - mean(values)) / pstdev(values) > threshold]


def forecast(periods: int = 3) -> dict:
    y = [r["value"] for r in monthly()]
    n = len(y)
    if n < 2:
        return {"forecast": [], "note": "Not enough data"}
    x_bar, y_bar = (n - 1) / 2, mean(y)
    slope = sum((i - x_bar) * (v - y_bar) for i, v in enumerate(y)) / sum((i - x_bar) ** 2 for i in range(n))
    return {"forecast": [round(y_bar + slope * (n + i - x_bar), 2) for i in range(periods)],
            "note": "Simple linear trend; low confidence on small data"}
