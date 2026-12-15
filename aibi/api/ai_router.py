from fastapi import APIRouter, Response
from pydantic import BaseModel

from aibi.entity.metric import DATASET, METRICS, TERMS
from aibi.service import semantic_service, agent_service, insight_service, investigation_agent, report_service
from aibi.service.analyst_service import AnalystService
from aibi.setting import Settings

router = APIRouter()


class Question(BaseModel):
    question: str


@router.get("/semantic")
def semantic():
    return semantic_service.describe()


@router.post("/ask")
def ask(q: Question):
    return AnalystService().ask(q.question)


@router.post("/analyze")
def analyze(q: Question):
    if not Settings.LLM_API_KEY:
        raise ValueError("The planner needs an AI key")
    return agent_service.plan_and_answer(q.question, AnalystService().ask)


@router.get("/investigate")
def investigate():
    return investigation_agent.investigate()


@router.get("/anomalies")
def anomalies():
    return insight_service.anomalies()


@router.get("/forecast")
def forecast(periods: int = 3):
    return insight_service.forecast(periods)


@router.get("/report/{fmt}")
def report(fmt: str, template: str = "sales"):
    return Response(report_service.build(fmt, template), media_type="application/octet-stream",
                    headers={"Content-Disposition": f"attachment; filename={template}.{fmt}"})
