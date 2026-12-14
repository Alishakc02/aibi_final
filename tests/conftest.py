import pytest

from aibi.setting import Settings


@pytest.fixture(autouse=True)
def no_auth(monkeypatch):
    monkeypatch.setattr(Settings, "APP_PASSWORD", "")
    monkeypatch.setattr(Settings, "APP_API_KEY", "")
    # tests must not depend on the local .env or call the real AI service
    monkeypatch.setattr(Settings, "APP_USERNAME", "admin")
    monkeypatch.setattr(Settings, "VIEWER_USERNAME", "viewer")
    monkeypatch.setattr(Settings, "VIEWER_PASSWORD", "")
    monkeypatch.setattr(Settings, "LLM_API_KEY", "")
    monkeypatch.setattr(Settings, "CSV_PATH", "examples/sales.csv")
    monkeypatch.setattr(Settings, "DATA_SOURCE", "csv")
