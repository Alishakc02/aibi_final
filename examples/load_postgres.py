"""Copy the sample CSV into PostgreSQL. Replaces the target table."""
import polars as pl
from sqlalchemy import create_engine

from aibi.setting import Settings

df = pl.read_csv(Settings.CSV_PATH, try_parse_dates=True)
engine = create_engine(Settings.DATABASE_URL)
df.to_pandas().to_sql(Settings.DATABASE_TABLE, engine, if_exists="replace", index=False)
print(f"Loaded {df.height} rows into {Settings.DATABASE_TABLE}")
