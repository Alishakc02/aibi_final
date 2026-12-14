import polars as pl
from sqlalchemy import MetaData, Table, create_engine, select

from aibi.repo.base_source import DataSource


class PostgresSource(DataSource):
    def __init__(self, url: str, table: str):
        self.engine = create_engine(url)
        self.table = table

    def load(self) -> pl.DataFrame:
        table = Table(self.table, MetaData(), autoload_with=self.engine)
        with self.engine.connect() as conn:
            rows = [dict(r) for r in conn.execute(select(table)).mappings()]
        df = pl.DataFrame(rows, infer_schema_length=None)
        if isinstance(df.schema.get("order_date"), pl.Datetime):
            df = df.with_columns(pl.col("order_date").dt.date())  # same type as the CSV
        return df
