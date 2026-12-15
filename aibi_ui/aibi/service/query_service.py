import duckdb

from aibi.entity.query import QueryRequest
from aibi.service.data_service import DataService, get_source


class QueryService:
    def run(self, req: QueryRequest) -> list[dict]:
        df = DataService(get_source(req.source)).load_data()

        def column(name: str) -> str:
            # only real column names reach the SQL text
            if name not in df.columns:
                raise ValueError(f"Unknown column: {name}")
            return '"' + name.replace('"', '""') + '"'

        value = f"{req.aggregation}({column(req.metric)})"
        if req.per_metric:
            value += f" / NULLIF({req.per_aggregation}({column(req.per_metric)}), 0)"
        value += " AS value"
        label = None
        if req.group_by:
            label = column(req.group_by)
            if req.date_part:
                label = f"CAST(date_trunc('{req.date_part}', {label}) AS DATE)"
        where = [f"{column(k)} = ?" for k in req.filters]

        params = list(req.filters.values())
        if req.month:
            where.append("strftime(order_date, '%Y-%m') = ?")
            params.append(req.month)

        sql = f"SELECT {label + ' AS label, ' if label else ''}{value} FROM data"
        if where:
            sql += " WHERE " + " AND ".join(where)
        if label:
            sql += " GROUP BY 1 ORDER BY 1"

        with duckdb.connect() as con:
            con.register("data", df)
            cur = con.execute(sql, params)
            names = [d[0] for d in cur.description]
            return [dict(zip(names, row)) for row in cur.fetchall()]
