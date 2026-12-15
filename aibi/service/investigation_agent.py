"""Investigation Agent: drills a monthly change down by region, product and customer."""
from aibi.entity.query import QueryRequest
from aibi.service import agent_service, insight_service
from aibi.service.query_service import QueryService

DIMENSIONS = ("region", "product", "customer")


def investigate() -> dict:
    result = insight_service.investigate()
    if "change" not in result:
        return result

    def values(dimension: str, month: str) -> dict:
        rows = QueryService().run(QueryRequest(group_by=dimension, month=month[:7]))
        return {r["label"]: r["value"] for r in rows}

    findings = []
    for dimension in DIMENSIONS:
        before, after = values(dimension, result["from"]), values(dimension, result["to"])
        changes = sorted(((k, after.get(k, 0) - before.get(k, 0)) for k in before.keys() | after.keys()),
                         key=lambda item: (item[1], str(item[0])))
        result[f"change_by_{dimension}"] = dict(changes)
        # the largest mover in the same direction as the total
        name, amount = changes[0] if result["change"] < 0 else changes[-1]
        if amount * result["change"] > 0:
            findings.append(f"Largest {dimension} contributor: {name} ({amount:+,.0f}).")
    result["lineage"] = agent_service.lineage()
    result["findings"] = findings or ["No single contributor moved with the total."]
    return result
