import pytest

from aibi.service import agent_service
from aibi.service.sql_service import run_sql
from aibi.util import llm
from aibi.util.context import allowed_region


@pytest.mark.parametrize("sql", [
    "DELETE FROM data", "SELECT 1; SELECT 2", "SELECT * FROM read_csv('examples/sales.csv')",
    "SELECT * FROM 'examples/sales.csv'", "SELECT * FROM df", "COPY data TO 'x.csv'",
])
def test_unsafe_sql_blocked(sql):
    with pytest.raises(Exception):
        run_sql(sql)


def test_sql_respects_region():
    token = allowed_region.set("East")
    try:
        assert run_sql("SELECT SUM(amount) AS value FROM data") == [{"value": 1640}]
    finally:
        allowed_region.reset(token)


def test_ai_sql_answer(monkeypatch):
    monkeypatch.setattr(llm, "ask_json", lambda s, q: {"sql": "SELECT MAX(amount) AS value FROM data"})
    assert agent_service.answer_with_sql("largest order")["rows"] == [{"value": 950}]
