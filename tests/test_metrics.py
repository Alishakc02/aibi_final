from fastapi.testclient import TestClient

from aibi.main import app
from aibi.util import metrics

client = TestClient(app)


def test_metrics_endpoint_is_prometheus_text():
    metrics.reset()
    client.get("/hc")
    r = client.get("/metrics")
    assert r.status_code == 200
    assert r.headers["content-type"].startswith("text/plain")
    assert "aibi_up 1" in r.text
    assert 'aibi_http_requests_total{method="GET",path="/hc",status="200"} 1' in r.text
    assert 'aibi_http_request_duration_seconds_count{method="GET",path="/hc"} 1' in r.text


def test_metrics_count_by_route_not_by_raw_url():
    metrics.reset()
    client.get("/no-such-page-1")
    client.get("/no-such-page-2")
    text = client.get("/metrics").text
    assert 'path="unmatched",status="404"} 2' in text
    assert "no-such-page" not in text


def test_failed_login_check_is_counted(monkeypatch):
    from aibi.setting import Settings
    monkeypatch.setattr(Settings, "AUTH_REQUIRED", True)
    metrics.reset()
    assert client.get("/schema").status_code == 401
    assert 'path="unauthorized",status="401"} 1' in client.get("/metrics").text
