import polars as pl

from aibi.repo.base_source import DataSource


class ParquetSource(DataSource):
    def __init__(self, path: str):
        self.path = path

    def load(self) -> pl.DataFrame:
        return pl.read_parquet(self.path)
