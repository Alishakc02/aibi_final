import pytest

from aibi.setting import Settings


@pytest.fixture(autouse=True)
def no_auth(monkeypatch):
    monkeypatch.setattr(Settings, "APP_PASSWORD", "")
    monkeypatch.setattr(Settings, "APP_API_KEY", "")
