# AIBI Platform

A prototype AI data analyst for sales data. Users ask questions in plain language, see charts and
dashboards, investigate changes, and download reports. Backend: Python / FastAPI. Frontend: Next.js / TypeScript.

## Project structure

```
aibi/                 Python backend package
  api/                Routes (login, data, AI endpoints)
  entity/             Request schemas and the semantic layer (datasets, metrics, terms)
  repo/               Data sources: CSV (Polars) and PostgreSQL behind one interface
  service/            Business logic: queries, analyst, agents, reports, validation
  util/               Logging context, LLM client, email
  main.py             FastAPI app (login, roles, audit log, request IDs)
  setting.py          Settings read from .env
aibi_ui/              Next.js dashboard
examples/             Sample data and PostgreSQL loader
tests/                Automated tests (pytest)
```

## Run it

Backend (Python 3.12+ and [uv](https://docs.astral.sh/uv/)):

```
cp .env.example .env      # then fill in your values
make install
make run                  # API docs at http://localhost:8000/docs
make test
```

Create the first admin account (the password is typed hidden and stored only as a hash):

```
uv run python -m aibi.create_user YOUR_NAME --role admin
```

Then log in on the dashboard, choosing "Admin". Admins create more accounts (viewers need a region) in the
**User accounts** section of the dashboard.

Frontend, in a second terminal:

```
cd aibi_ui
npm install
npm run dev               # http://localhost:3000
```

Open the dashboard at exactly `http://localhost:3000`; the backend only accepts that address.

## Configuration (.env)

| Setting | Purpose |
|---|---|
| `CSV_PATH` | Sample data file |
| `DATA_SOURCE` | `csv` (default) or `postgres` |
| `DATABASE_URL`, `DATABASE_TABLE` | PostgreSQL connection, for example `postgresql+psycopg2://user:password@localhost:5432/aibi` |
| `LLM_API_KEY`, `LLM_MODEL` | AI model for plain-language questions, AI-written SQL, the planner and report summaries |
| `USERS_DB_URL` | Where accounts are stored (default `sqlite:///users.db`) |
| `APP_SECRET` | Optional key that signs login tokens; if empty, everyone logs in again after a restart |
| `APP_API_KEY` | Optional key (`x-api-key` header) for API clients; gives admin-level access |
| `REPORT_EVERY_HOURS` | Saves a scheduled PDF report to `reports/` (0 = off) |
| `SMTP_HOST`, `SMTP_PORT`, `SMTP_USER`, `SMTP_PASSWORD`, `REPORT_TO` | Optional email delivery of scheduled reports |

Never commit `.env`. To copy the sample CSV into PostgreSQL:
`PYTHONPATH=. uv run --with pandas python examples/load_postgres.py` (this replaces the target table).

## What it does

- **Data:** CSV and PostgreSQL behind one data interface; schema, preview and statistics endpoints.
- **Analytics:** sum, average, count, min, max, grouping, filters and date-based analysis with DuckDB; chart-ready JSON.
- **Semantic layer:** dataset description with column types, relationships, metric definitions
  (Revenue = SUM(amount), Orders = COUNT(order_id), Average Order Value = Revenue / Orders) and business terms.
- **AI analyst:** plain-language questions answered from the defined metrics. Questions the metrics cannot
  answer get AI-written SQL, which is checked to be a single read-only query on an isolated copy of the
  allowed data. Answers include the data used, metric, query, explanation and lineage.
- **Agents:** an investigation agent (breaks a revenue change down by region, product and customer),
  anomaly detection, a simple trend forecast, a question planner, and a reporting agent that writes the
  report summary and falls back to a standard summary if the text contains numbers not in the data.
- **Result checks:** empty, negative and extreme results are flagged.
- **Dashboard:** KPI cards, filters, charts (bar, line, pie), tables, a kept history of answers,
  Explain, Investigate and Plan buttons, and report downloads.
- **Reports:** two templates (sales, and product and customer) as PDF and Excel.
- **Security and operations:** accounts in a database with scrypt-hashed, salted passwords, admin and viewer roles chosen at login (the role must match the account), an admin screen for creating accounts, region-based data permissions applied to every
  query and report, an audit log (`logs/audit.log`), request IDs on every response and log line,
  automated tests, a Dockerfile and CI (GitHub Actions).

## Limitations

This is a prototype, not the full platform in the specification.

- **Not built:** SSO, tenant isolation, PII masking, streaming (Kafka), ClickHouse/Iceberg, OpenTelemetry
  tracing, metrics dashboards, a workflow engine, and separate agent services.
- **Not fully tested:** email delivery, the Docker image, and PostgreSQL with larger data.
- **Planner and AI features** need `LLM_API_KEY`; without it the analyst only understands simple questions.
- **Each question stands alone:** there is no conversation memory, so follow-ups such as "what about the North?" are not understood.
- **Accounts:** there is no password reset, account deletion, login lockout or SSO yet; the first admin is created from the command line.
- The forecast is a simple linear trend and is low confidence on small data.
- Lineage records the dataset, source, region limit and request ID per answer; it is not a full lineage graph.
