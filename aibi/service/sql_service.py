import logging

import duckdb

from aibi.service.data_service import DataService, get_source

audit = logging.getLogger("aibi.audit")


def run_sql(sql: str, source: str = "csv", limit: int = 200) -> list[dict]:
    """Run untrusted SQL: one SELECT, against an in-memory copy of the allowed rows only."""
    statements = duckdb.extract_statements(sql)
    if len(statements) != 1 or statements[0].type != duckdb.StatementType.SELECT:
        raise ValueError("Only a single SELECT query is allowed")
    df = DataService(get_source(source)).load_data()  # region limit already applied
    config = {"python_enable_replacements": False, "memory_limit": "256MB", "threads": 1}
    with duckdb.connect(config=config) as con:
        con.register("data", df)
        con.execute("SET enable_external_access = false")  # no files or network
        con.execute("SET lock_configuration = true")
        audit.info("sql=%r", sql)
        cur = con.execute(statements[0])
        names = [d[0] for d in cur.description]
        return [dict(zip(names, row)) for row in cur.fetchmany(limit)]
