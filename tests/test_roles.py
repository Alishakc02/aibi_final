from fastapi.testclient import TestClient

from aibi.main import app
from aibi.repo import user_repo
from aibi.setting import Settings

client = TestClient(app)


def headers(user, password, role):
    r = client.post("/login", json={"username": user, "password": password, "role": role})
    return {"Authorization": f"Bearer {r.json()['token']}"}


def test_viewer_sees_only_own_region(monkeypatch):
    monkeypatch.setattr(Settings, "AUTH_REQUIRED", True)
    user_repo.create("boss", "admin-pass-1", "admin")
    user_repo.create("east", "viewer-pass-1", "viewer", "East")
    viewer, admin = headers("east", "viewer-pass-1", "viewer"), headers("boss", "admin-pass-1", "admin")

    def total(who):
        return client.post("/query", json={}, headers=who).json()[0]["value"]

    assert (total(viewer), total(admin)) == (1640, 3260)
    rows = client.get("/data/csv/preview?limit=100", headers=viewer).json()
    assert {r["region"] for r in rows} == {"East"}
