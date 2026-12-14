from fastapi.testclient import TestClient

from aibi.main import app
from aibi.setting import Settings

client = TestClient(app)


def test_login(monkeypatch):
    monkeypatch.setattr(Settings, "APP_PASSWORD", "test-pass")
    assert client.get("/data/csv/schema").status_code == 401
    assert client.post("/login", json={"username": "admin", "password": "no"}).status_code == 401
    token = client.post("/login", json={"username": "admin", "password": "test-pass"}).json()["token"]
    assert client.get("/data/csv/schema", headers={"Authorization": f"Bearer {token}"}).status_code == 200
    assert client.get("/data/csv/schema", headers={"Authorization": "Bearer 9999999999.bad"}).status_code == 401
