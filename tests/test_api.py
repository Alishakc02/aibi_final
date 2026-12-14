from fastapi.testclient import TestClient

from aibi.main import app

client = TestClient(app)


def test_statistics():
    assert client.get("/data/csv/statistics").json()["row_count"] == 6


def test_total_revenue():
    assert client.post("/query", json={}).json() == [{"value": 3260}]


def test_monthly_chart():
    r = client.post("/chart", json={"group_by": "order_date", "date_part": "month"}).json()
    assert r["values"] == [1350, 720, 1190]


def test_bad_column():
    assert client.post("/query", json={"metric": "nope"}).status_code == 400


def test_ask_and_reports():
    assert "East" in client.post("/ask", json={"question": "revenue by region"}).json()["answer"]
    assert client.get("/report/pdf").content.startswith(b"%PDF")
    assert client.get("/report/xlsx").status_code == 200


def test_insights():
    assert client.get("/investigate").json()["change"] == 470
    assert len(client.get("/forecast").json()["forecast"]) == 3
