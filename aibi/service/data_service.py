import polars as pl

from aibi.repo.base_source import DataSource
from aibi.repo.csv_source import CsvSource
from aibi.repo.parquet_source import ParquetSource
from aibi.repo.postgres_source import PostgresSource
from aibi.setting import Settings
from aibi.util.context import allowed_region


def get_source(name: str) -> DataSource:
    if name == "csv" and Settings.DATA_SOURCE == "postgres":
        name = "postgres"  # run the whole app from PostgreSQL
    if name == "csv":
        # CSV_PATH may also point to a Parquet file
        if Settings.CSV_PATH.lower().endswith(".parquet"):
            return ParquetSource(Settings.CSV_PATH)
        return CsvSource(Settings.CSV_PATH)
    if name == "postgres" and Settings.DATABASE_URL:
        return PostgresSource(Settings.DATABASE_URL, Settings.DATABASE_TABLE)
    raise ValueError(f"Source not available: {name}")


class DataService:
    def __init__(self, source: DataSource):
        self.source = source

    def load_data(self):
        df = self.source.load()
        region = allowed_region.get()
        if region is None:
            return df
        # every query, preview and report passes through here
        if "region" not in df.columns:
            raise ValueError("This data cannot be limited by region")
        return df.filter(pl.col("region") == region)

    def get_schema(self):
        return {c: str(t) for c, t in self.load_data().schema.items()}

    def get_preview(self, limit: int = 5):
        return self.load_data().head(limit).to_dicts()

    def get_statistics(self):
        df = self.load_data()
        return {"row_count": df.height, "columns": df.columns, "statistics": df.describe().to_dicts()}
