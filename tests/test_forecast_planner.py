from datetime import date

from aibi.service import agent_service, insight_service
from aibi.service.analyst_service import AnalystService


def months(values):
    return [{"label": date(2026, i + 1, 1), "value": v} for i, v in enumerate(values)]


def test_forecast_follows_a_clean_trend(monkeypatch):
    monkeypatch.setattr(insight_service, "complete_months", lambda: months(range(100, 220, 10)))
    result = insight_service.forecast(3)
    assert result["forecast"] == [220.0, 230.0, 240.0]
    assert result["confidence"] == "high"
    assert all(lo <= f <= hi for lo, f, hi in zip(result["lower"], result["forecast"], result["upper"]))


def test_noisy_or_short_history_is_low_confidence(monkeypatch):
    monkeypatch.setattr(insight_service, "complete_months", lambda: months([100, 400, 90, 500, 80, 450]))
    assert insight_service.forecast()["confidence"] == "low"
    monkeypatch.setattr(insight_service, "complete_months", lambda: months([100, 110]))
    assert insight_service.forecast()["forecast"] == []


def test_forecast_never_goes_negative(monkeypatch):
    monkeypatch.setattr(insight_service, "complete_months", lambda: months([500, 400, 300, 200, 100, 50]))
    assert min(insight_service.forecast(6)["forecast"]) >= 0


def test_rule_planner_splits_a_complex_question():
    steps = agent_service.rule_plan("why did revenue drop and which region and product is biggest")
    assert steps == ["why did revenue decrease", "revenue by region", "revenue by product"]


def test_planner_works_without_an_ai_key():
    result = agent_service.plan_and_answer("why did revenue drop and which region is biggest", AnalystService().ask)
    assert result["planner"] == "rules" and len(result["steps"]) == 2
    assert all(step.get("answer") for step in result["steps"])


def test_free_form_question_without_key_explains_why():
    assert "AI key" in AnalystService().ask("what is the weather")["answer"]


def test_ask_splits_a_multi_part_question_by_itself():
    from fastapi.testclient import TestClient
    from aibi.main import app
    r = TestClient(app).post("/ask", json={"question": "why did revenue drop and which region and product is biggest"}).json()
    assert [s["question"] for s in r["steps"]] == ["why did revenue decrease", "revenue by region", "revenue by product"]
    assert all(s.get("answer") for s in r["steps"])
    single = TestClient(app).post("/ask", json={"question": "revenue by region"}).json()
    assert "steps" not in single and single["rows"]


def test_ai_planner_cannot_drop_the_why_step(monkeypatch):
    from aibi.setting import Settings
    from aibi.util import llm
    monkeypatch.setattr(Settings, "LLM_API_KEY", "test")
    monkeypatch.setattr(llm, "ask_json", lambda s, q: {"steps": ["revenue by region", "revenue by product"]})
    r = agent_service.plan_and_answer("why did revenue drop and which region and product is biggest", AnalystService().ask)
    assert [s["question"] for s in r["steps"]] == ["why did revenue decrease", "revenue by region", "revenue by product"]
    assert r["planner"] == "ai"
