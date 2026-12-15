from fastapi.testclient import TestClient

from aibi.main import app

client = TestClient(app)


def test_every_response_has_a_request_id():
    r = client.get("/hc")
    assert len(r.headers["X-Request-ID"]) == 8
    assert r.headers["X-Request-ID"] != client.get("/hc").headers["X-Request-ID"]


def test_answer_lineage_matches_the_request_id():
    r = client.post("/ask", json={"question": "revenue by region"})
    lineage = r.json()["lineage"]
    assert lineage["request_id"] == r.headers["X-Request-ID"]
    assert lineage["source"].startswith("csv")


def test_investigation_has_lineage():
    assert "request_id" in client.get("/investigate").json()["lineage"]
