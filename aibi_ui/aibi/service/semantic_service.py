"""Semantic query layer: business names in, validated query fields out."""
from aibi.entity.metric import DATASET, METRICS, TERMS

QUERY_FIELDS = ("metric", "aggregation", "per_metric", "per_aggregation")


def resolve_term(word: str) -> str:
    return TERMS.get(word.lower(), word.lower())


def metric_fields(name: str) -> dict:
    """The query fields for a defined metric; refuses undefined names."""
    key = resolve_term(name)
    if key not in METRICS:
        raise ValueError(f"Undefined metric: {name}")
    return {k: v for k, v in METRICS[key].items() if k in QUERY_FIELDS}


def describe() -> dict:
    return {"dataset": DATASET, "metrics": METRICS, "terms": TERMS}
