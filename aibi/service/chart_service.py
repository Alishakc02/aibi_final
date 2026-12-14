from aibi.entity.query import ChartRequest
from aibi.service.query_service import QueryService


class ChartService:
    def build(self, req: ChartRequest) -> dict:
        if not req.group_by:
            raise ValueError("group_by is required for a chart")
        rows = QueryService().run(req)
        return {
            "type": req.chart_type,
            "labels": [str(r["label"]) for r in rows],
            "values": [r["value"] for r in rows],
        }
