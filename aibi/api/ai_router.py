from fastapi import APIRouter, Response
from pydantic import BaseModel

from aibi.entity.metric import DATASET, METRICS, TERMS
from aibi.service import insight_service, report_service
from aibi.service.analyst_service import AnalystService

router = APIRouter()


class Question(BaseModel):
    question: str


@router.get("/semantic")
def semantic():
    return {"dataset": DATASET, "metrics": METRICS, "terms": TERMS}


@router.post("/ask")
def ask(q: Question):
    return AnalystService().ask(q.question)


@router.get("/investigate")
def investigate():
    return insight_service.investigate()


@router.get("/anomalies")
def anomalies():
    return insight_service.anomalies()


@router.get("/forecast")
def forecast(periods: int = 3):
    return insight_service.forecast(periods)


@router.get("/report/{fmt}")
def report(fmt: str):
    return Response(report_service.build(fmt), media_type="application/octet-stream",
                    headers={"Content-Disposition": f"attachment; filename=sales.{fmt}"})
