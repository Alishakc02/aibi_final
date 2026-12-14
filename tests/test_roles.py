from fastapi.testclient import TestClient

from aibi.main import app
from aibi.setting import Settings

client = TestClient(app)


def test_viewer_sees_only_own_region(monkeypatch):
    for name, value in {"APP_PASSWORD": "admin-pass", "VIEWER_PASSWORD": "view-pass",
                        "VIEWER_REGION": "East"}.items():
        monkeypatch.setattr(Settings, name, value)

    def headers(user, password):
        token = client.post("/login", json={"username": user, "password": password}).json()["token"]
        return {"Authorization": f"Bearer {token}"}

    viewer, admin = headers("viewer", "view-pass"), headers(Settings.APP_USERNAME, "admin-pass")

    def total(who):
        return client.post("/query", json={}, headers=who).json()[0]["value"]

    assert (total(viewer), total(admin)) == (1640, 3260)
    rows = client.get("/data/csv/preview?limit=100", headers=viewer).json()
    assert {r["region"] for r in rows} == {"East"}
