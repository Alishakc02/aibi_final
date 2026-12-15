"""Checks an answer's rows before it is shown, so odd results are flagged, not hidden."""
from statistics import median


def check(rows: list[dict]) -> list[str]:
    warnings = []
    if not rows:
        return ["No data was returned."]
    values = [r["value"] for r in rows if isinstance(r.get("value"), (int, float))]
    if any(v < 0 for v in values):
        warnings.append("Some values are negative. Check the source data.")
    if len(values) >= 4:
        typical = median(values)
        if typical > 0 and any(v > 10 * typical for v in values):
            warnings.append("One value is more than 10 times the typical value. Check for outliers.")
    return warnings
