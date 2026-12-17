import polars as pl

from aibi.entity.query import QueryRequest
from aibi.service.query_service import QueryService
from aibi.setting import Settings


def test_parquet_gives_same_answer_as_csv(tmp_path, monkeypatch):
    request = QueryRequest(group_by="region")
    from_csv = QueryService().run(request)

    path = tmp_path / "sales.parquet"
    pl.read_csv("examples/sales.csv", try_parse_dates=True).write_parquet(path)
    monkeypatch.setattr(Settings, "CSV_PATH", str(path))

    assert QueryService().run(request) == from_csv
