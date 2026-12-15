from typing import Literal, Optional

from pydantic import BaseModel


class QueryRequest(BaseModel):
    source: str = "csv"
    metric: str = "amount"
    aggregation: Literal["sum", "avg", "count", "min", "max"] = "sum"
    per_metric: Optional[str] = None  # divide by this aggregate (for ratio metrics)
    per_aggregation: Literal["sum", "avg", "count", "min", "max"] = "count"
    group_by: Optional[str] = None
    date_part: Optional[Literal["day", "month", "year"]] = None
    month: Optional[str] = None
    filters: dict[str, str | int | float] = {}


class ChartRequest(QueryRequest):
    chart_type: Literal["line", "bar", "pie"] = "bar"
