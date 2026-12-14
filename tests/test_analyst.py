from datetime import date

import pytest

from aibi.service import analyst_service, insight_service
from aibi.setting import Settings


@pytest.fixture(autouse=True)
def offline(monkeypatch):
    monkeypatch.setattr(Settings, "LLM_API_KEY", "")
    monkeypatch.setattr(analyst_service, "today", lambda: date(2026, 12, 14))


def ask(question):
    return analyst_service.AnalystService().ask(question)


@pytest.mark.parametrize("question,value", [
    ("revenue in East", 1640),
    ("how many orders last month", 2),
    ("total revenue this month", 1190),
])
def test_values(question, value):
    assert ask(question)["rows"][0]["value"] == value


def test_why():
    assert "decreased by 630" in ask("why did revenue decrease")["answer"]


@pytest.mark.parametrize("question", [
    "revenue excluding East", "revenue last year", "revenue in East and West",
    "why did East revenue drop", "profit by region",
])
def test_refuses(question):
    assert ask(question)["answer"].startswith("I cannot")


def months(values):
    return [{"label": date(2025, i + 1, 1), "value": v} for i, v in enumerate(values)]


def test_anomaly_and_forecast(monkeypatch):
    monkeypatch.setattr(insight_service, "monthly", lambda: months([100, 110, 105, 95, 100, 900]))
    assert [r["value"] for r in insight_service.anomalies()] == [900]
    assert len(insight_service.forecast()["forecast"]) == 3
