from fastapi import APIRouter

from aibi.entity.query import ChartRequest, QueryRequest
from aibi.service.chart_service import ChartService
from aibi.service.data_service import DataService, get_source
from aibi.service.query_service import QueryService

router = APIRouter()


@router.get("/data/{source}/schema")
def schema(source: str):
    return DataService(get_source(source)).get_schema()


@router.get("/data/{source}/preview")
def preview(source: str, limit: int = 5):
    return DataService(get_source(source)).get_preview(limit)


@router.get("/data/{source}/statistics")
def statistics(source: str):
    return DataService(get_source(source)).get_statistics()


@router.post("/query")
def query(req: QueryRequest):
    return QueryService().run(req)


@router.post("/chart")
def chart(req: ChartRequest):
    return ChartService().build(req)
