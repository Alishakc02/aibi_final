import pytest

from aibi.setting import Settings


@pytest.fixture(autouse=True)
def isolated_settings(monkeypatch, tmp_path):
    # tests must not depend on the local .env, the real accounts or the real AI service
    monkeypatch.setattr(Settings, "AUTH_REQUIRED", False)
    monkeypatch.setattr(Settings, "APP_API_KEY", "")
    monkeypatch.setattr(Settings, "USERS_DB_URL", f"sqlite:///{tmp_path}/users.db")
    monkeypatch.setattr(Settings, "LLM_API_KEY", "")
    monkeypatch.setattr(Settings, "CSV_PATH", "examples/sales.csv")
    monkeypatch.setattr(Settings, "DATA_SOURCE", "csv")
