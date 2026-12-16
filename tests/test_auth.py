from fastapi.testclient import TestClient

from aibi.main import app
from aibi.repo import user_repo
from aibi.setting import Settings

client = TestClient(app)


def test_login(monkeypatch):
    monkeypatch.setattr(Settings, "AUTH_REQUIRED", True)
    user_repo.create("alisha", "test-pass-1", "admin")
    assert client.get("/data/csv/schema").status_code == 401
    wrong = {"username": "alisha", "password": "no", "role": "admin"}
    assert client.post("/login", json=wrong).status_code == 401
    good = {"username": "alisha", "password": "test-pass-1", "role": "admin"}
    token = client.post("/login", json=good).json()["token"]
    assert client.get("/data/csv/schema", headers={"Authorization": f"Bearer {token}"}).status_code == 200
    assert client.get("/data/csv/schema", headers={"Authorization": "Bearer 9999999999.bad"}).status_code == 401
