from datetime import date
from statistics import mean, median

from aibi.entity.query import QueryRequest
from aibi.service.query_service import QueryService


def monthly() -> list[dict]:
    return QueryService().run(QueryRequest(group_by="order_date", date_part="month"))


def complete_months() -> list[dict]:
    """Finished months only, with months that had no orders filled in as 0."""
    current = date.today().replace(day=1)
    values = {r["label"]: r["value"] for r in monthly() if r["label"] and r["label"] < current}
    if not values:
        return []
    rows, month = [], min(values)
    while month < current:
        rows.append({"label": month, "value": values.get(month, 0)})
        month = date(month.year + month.month // 12, month.month % 12 + 1, 1)
    return rows


def investigate() -> dict:
    rows = complete_months()
    if len(rows) < 2:
        return {"message": "Not enough data"}
    prev, last = rows[-2], rows[-1]

    def by_region(row):
        month = str(row["label"])[:7]
        return {r["label"]: r["value"] for r in QueryService().run(QueryRequest(group_by="region", month=month))}

    a, b = by_region(prev), by_region(last)
    changes = sorted(((k, b.get(k, 0) - a.get(k, 0)) for k in a.keys() | b.keys()), key=lambda x: x[1])
    return {"from": str(prev["label"]), "to": str(last["label"]), "change": last["value"] - prev["value"],
            "change_by_region": dict(changes), "note": "Compares the last two finished months. Shows contribution, not proven cause."}


def anomalies(threshold: float = 3.5) -> list[dict]:
    """Modified z-score (median based), so one spike cannot hide itself."""
    rows = complete_months()
    if len(rows) < 6:
        return []
    values = [r["value"] for r in rows]
    mid = median(values)
    deviations = [abs(v - mid) for v in values]
    mad = median(deviations)
    scale = mad / 0.6745 if mad else 1.253314 * mean(deviations)
    if not scale:
        return []
    return [r for r, d in zip(rows, deviations) if d / scale > threshold]


def forecast(periods: int = 3) -> dict:
    y = [r["value"] for r in complete_months()]
    n = len(y)
    if n < 3:
        return {"forecast": [], "note": "Need at least 3 finished months"}
    x_bar, y_bar = (n - 1) / 2, mean(y)
    slope = sum((i - x_bar) * (v - y_bar) for i, v in enumerate(y)) / sum((i - x_bar) ** 2 for i in range(n))
    return {"forecast": [max(0, round(y_bar + slope * (n + i - x_bar), 2)) for i in range(periods)],
            "note": "Simple linear trend of finished months; low confidence on small data"}
