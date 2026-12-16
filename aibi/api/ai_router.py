import smtplib

from fastapi import APIRouter, HTTPException, Request, Response
from pydantic import BaseModel

from aibi.entity.metric import DATASET, METRICS, TERMS
from aibi.service import semantic_service, agent_service, insight_service, investigation_agent, report_service
from aibi.service.analyst_service import AnalystService
from aibi.api.auth import require_admin
from aibi.setting import Settings
from aibi.util import mailer

router = APIRouter()


class Question(BaseModel):
    question: str


@router.get("/semantic")
def semantic():
    return semantic_service.describe()


@router.post("/ask")
def ask(q: Question):
    analyst = AnalystService()
    result = analyst.ask(q.question)
    unanswered = str(result.get("answer", "")).startswith(("I cannot", "I could not"))
    # a question with several parts is split into steps instead of being refused
    if unanswered and len(agent_service.rule_plan(q.question)) >= 2:
        return agent_service.plan_and_answer(q.question, analyst.ask)
    return result


@router.post("/analyze")
def analyze(q: Question):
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


class EmailRequest(BaseModel):
    fmt: str = "pdf"
    template: str = "sales"


@router.post("/report/email")
def email_report(body: EmailRequest, request: Request):
    require_admin(request)
    if not mailer.is_configured():
        raise ValueError("Email is not set up. Set SMTP_HOST and REPORT_TO in .env")
    data = report_service.build(body.fmt, body.template)
    try:
        mailer.send_report(data, body.fmt, body.template)
    except (smtplib.SMTPException, OSError) as error:
        raise HTTPException(502, f"Could not send the email: {type(error).__name__}")
    return {"sent": True, "to": Settings.REPORT_TO}


@router.get("/report/{fmt}")
def report(fmt: str, template: str = "sales"):
    return Response(report_service.build(fmt, template), media_type="application/octet-stream",
                    headers={"Content-Disposition": f"attachment; filename={template}.{fmt}"})
