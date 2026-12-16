import io

import pytest
from openpyxl import load_workbook

from aibi.service import report_service


@pytest.mark.parametrize("template", ["sales", "products", "regions", "trend"])
def test_every_template_builds_both_formats(template):
    assert report_service.build("pdf", template).startswith(b"%PDF")
    assert load_workbook(io.BytesIO(report_service.build("xlsx", template))).sheetnames


def test_regions_shares_add_up_to_100():
    spec = report_service.regions_spec()
    assert sum(row[2] for row in spec["sections"][0]["rows"]) == pytest.approx(100)
    assert sum(row[2] for row in spec["sections"][1]["rows"]) == pytest.approx(3260)


def test_trend_changes_are_correct(monkeypatch):
    from datetime import date
    from aibi.service import insight_service
    monkeypatch.setattr(insight_service, "complete_months", lambda: [
        {"label": date(2026, m, 1), "value": v} for m, v in ((1, 100), (2, 150), (3, 120))])
    rows = report_service.trend_spec()["sections"][0]["rows"]
    assert rows[1][2:] == [50, 50.0] and rows[2][2:] == [-30, -20.0]


def test_unknown_template_is_refused():
    with pytest.raises(ValueError):
        report_service.build("pdf", "nope")
