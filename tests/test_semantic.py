import pytest

from aibi.entity.query import QueryRequest
from aibi.service import semantic_service
from aibi.service.query_service import QueryService


def test_average_order_value_is_revenue_divided_by_orders():
    revenue = QueryService().run(QueryRequest(**semantic_service.metric_fields("revenue")))[0]["value"]
    orders = QueryService().run(QueryRequest(**semantic_service.metric_fields("orders")))[0]["value"]
    aov = QueryService().run(QueryRequest(**semantic_service.metric_fields("average_order_value")))[0]["value"]
    assert aov == pytest.approx(revenue / orders)


def test_ratio_metric_works_with_grouping():
    req = QueryRequest(**semantic_service.metric_fields("average_order_value"), group_by="region")
    assert {r["label"] for r in QueryService().run(req)} == {"East", "North", "West"}


def test_terms_and_unknown_metrics():
    assert semantic_service.resolve_term("client") == "customer"
    with pytest.raises(ValueError):
        semantic_service.metric_fields("profit")


def test_every_column_has_a_type_and_description():
    from aibi.entity.metric import DATASET
    assert set(DATASET["columns"]) == set(DATASET["column_types"]) == set(DATASET["column_descriptions"])
