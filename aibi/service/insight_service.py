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


def holt(values: list[float], periods: int) -> dict:
    """Holt's linear smoothing: the level and trend settings are chosen to fit the past best."""
    best = None
    for alpha in (0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9):
        for beta in (0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9):
            level, trend, errors = values[0], values[1] - values[0], []
            for v in values[1:]:
                errors.append(v - (level + trend))
                new_level = alpha * v + (1 - alpha) * (level + trend)
                trend = beta * (new_level - level) + (1 - beta) * trend
                level = new_level
            sse = sum(e * e for e in errors)
            if best is None or sse < best[0]:
                best = (sse, level, trend, len(errors))
    sse, level, trend, count = best
    sigma = (sse / count) ** 0.5  # typical one-month error on the past data
    points = []
    for h in range(1, periods + 1):
        middle, spread = level + h * trend, 1.28 * sigma * h ** 0.5  # about an 80% range
        points.append((max(0, round(middle, 2)), max(0, round(middle - spread, 2)), round(middle + spread, 2)))
    return {"forecast": [p[0] for p in points], "lower": [p[1] for p in points],
            "upper": [p[2] for p in points], "typical_error": round(sigma, 2)}


def forecast(periods: int = 3) -> dict:
    y = [r["value"] for r in complete_months()]
    if len(y) < 3:
        return {"forecast": [], "note": "Need at least 3 finished months"}
    result = holt(y, periods)
    relative_error = result["typical_error"] / (mean(y) or 1)
    result["confidence"] = "low" if len(y) < 12 or relative_error > 0.3 else "medium" if relative_error > 0.15 else "high"
    result["method"] = "Holt linear smoothing (trend only, no seasonality)"
    result["note"] = (f"Based on {len(y)} finished months. The range is about 80%. "
                      "A trend forecast cannot predict one-off events.")
    return result
