from aibi.repo.base_source import DataSource
from aibi.repo.csv_source import CsvSource
from aibi.repo.postgres_source import PostgresSource
from aibi.setting import Settings


def get_source(name: str) -> DataSource:
    if name == "csv":
        return CsvSource(Settings.CSV_PATH)
    if name == "postgres" and Settings.DATABASE_URL:
        return PostgresSource(Settings.DATABASE_URL, Settings.DATABASE_TABLE)
    raise ValueError(f"Source not available: {name}")


class DataService:
    def __init__(self, source: DataSource):
        self.source = source

    def load_data(self):
        return self.source.load()

    def get_schema(self):
        return {c: str(t) for c, t in self.load_data().schema.items()}

    def get_preview(self, limit: int = 5):
        return self.load_data().head(limit).to_dicts()

    def get_statistics(self):
        df = self.load_data()
        return {"row_count": df.height, "columns": df.columns, "statistics": df.describe().to_dicts()}
