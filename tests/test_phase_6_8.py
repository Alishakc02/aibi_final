from fastapi.testclient import TestClient

from aibi.main import app
from aibi.service import report_service, result_validator

client = TestClient(app)


def test_validator_flags_odd_results():
    assert result_validator.check([]) == ["No data was returned."]
    assert any("negative" in w for w in result_validator.check([{"value": -5}]))
    assert any("10 times" in w for w in result_validator.check([{"value": v} for v in (1, 1, 1, 1, 50)]))
    assert result_validator.check([{"value": v} for v in (10, 12, 11, 13)]) == []


def test_answers_carry_warnings_list():
    assert client.post("/ask", json={"question": "revenue by region"}).json()["warnings"] == []


def test_second_report_template():
    assert report_service.build("pdf", "products").startswith(b"%PDF")
    assert client.get("/report/xlsx?template=products").status_code == 200
    assert client.get("/report/pdf?template=nope").status_code == 400
