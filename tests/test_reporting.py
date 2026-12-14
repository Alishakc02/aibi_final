from aibi.service import report_service, reporting_agent
from aibi.setting import Settings
from aibi.util import llm

FACTS = {"total_revenue": 3260, "orders": 6}


def narrate(monkeypatch, reply):
    monkeypatch.setattr(Settings, "LLM_API_KEY", "test")
    monkeypatch.setattr(llm, "ask_json", lambda s, q: {"summary": reply})
    return reporting_agent.narrative(FACTS, "standard")


def test_verified_text_is_used(monkeypatch):
    assert narrate(monkeypatch, "Revenue was 3,260 from 6 orders.") == "Revenue was 3,260 from 6 orders."


def test_invented_number_is_rejected(monkeypatch):
    assert narrate(monkeypatch, "Revenue grew 25 percent.") == "standard"


def test_pdf_builds_with_ai_text(monkeypatch):
    narrate(monkeypatch, "Sales <were> recorded.")
    assert report_service.build("pdf").startswith(b"%PDF")
