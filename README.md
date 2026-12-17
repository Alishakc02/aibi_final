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

## Run with Docker

Needs Docker Desktop (or any Docker engine with Compose). From the repo root:

- Dashboard: http://localhost:3000 (open exactly this address; the backend only accepts it)
- API docs: http://localhost:8000/docs, health check: http://localhost:8000/hc

Create the first admin account in a second terminal:

Stop with `docker compose down`. Accounts, logs and reports are kept in Docker volumes, so they survive restarts. Shortcuts: `make docker-up`, `make docker-down`. CI builds both images on every push.

## Monitoring and publishing

The backend serves Prometheus metrics at http://localhost:8000/metrics: request counts by method, route and status, request time, and uptime (counts only, no data; do not expose this port publicly). Every response and log line also carries a request ID (`X-Request-ID`) that ties a request to its audit log lines and answer lineage.

To see the metrics in Prometheus (optional):

```
make docker-monitor       # then open http://localhost:9090 and try aibi_http_requests_total
```

On every push to `main`, CI runs the tests, builds both images and, if they pass, publishes them to GitHub Container Registry as `ghcr.io/<owner>/aibi-backend` and `ghcr.io/<owner>/aibi-frontend` (tags `latest` and the commit id).

## Configuration (.env)

| Setting | Purpose |
|---|---|
| `CSV_PATH` | Sample data file (CSV or Parquet) |
| `DATA_SOURCE` | `csv` (default) or `postgres` |
| `DATABASE_URL`, `DATABASE_TABLE` | PostgreSQL connection, for example `postgresql+psycopg2://user:password@localhost:5432/aibi` |
| `LLM_API_KEY`, `LLM_MODEL` | AI model for plain-language questions, AI-written SQL, the planner and report summaries |
| `USERS_DB_URL` | Where accounts are stored (default `sqlite:///users.db`) |
| `APP_SECRET` | Optional key that signs login tokens; if empty, everyone logs in again after a restart |
| `APP_API_KEY` | Optional key (`x-api-key` header) for API clients; gives admin-level access |
| `REPORT_EVERY_HOURS` | Saves a scheduled PDF report to `reports/` (0 = off) |
| `SMTP_HOST`, `SMTP_PORT`, `SMTP_USER`, `SMTP_PASSWORD`, `SMTP_FROM`, `REPORT_TO` | Optional email delivery. Admins can email a report from the dashboard; scheduled reports are emailed too. Port 465 uses SSL, other ports use STARTTLS (`SMTP_TLS=false` switches it off for a local test server). Reports are only ever sent to `REPORT_TO`. |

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
  anomaly detection, a forecast (Holt linear smoothing with a range and a confidence label), a question planner (uses the AI model when a key is set, and simple rules otherwise), and a reporting agent that writes the
  report summary and falls back to a standard summary if the text contains numbers not in the data.
- **Result checks:** empty, negative and extreme results are flagged.
- **Dashboard:** KPI cards, filters, charts (bar, line, pie), tables, a kept history of answers,
  Explain, Investigate and Plan buttons, and report downloads.
- **Reports:** four templates (sales overview, products and customers, regions, revenue trend with forecast) as PDF and Excel, downloadable or emailed by an admin.
- **Security and operations:** accounts in a database with scrypt-hashed, salted passwords, admin and viewer roles chosen at login (the role must match the account), an admin screen for creating accounts, region-based data permissions applied to every
  query and report, an audit log (`logs/audit.log`), request IDs on every response and log line,
  automated tests, a Dockerfile and CI (GitHub Actions).

## Limitations

This is a prototype, not the full platform in the specification.

- **Not built:** SSO, tenant isolation, PII masking, streaming (Kafka), ClickHouse/Iceberg, OpenTelemetry
  tracing, metrics dashboards, a workflow engine, and separate agent services.
- **Not fully tested:** PostgreSQL with larger data. Email delivery was tested with Gmail. The Docker setup (backend, frontend, Compose) was run end to end on macOS; the frontend is built for `http://localhost:8000` and the backend only allows `http://localhost:3000`, so deploying elsewhere means changing both.
- **AI-written SQL and free-form questions** need `LLM_API_KEY`. Without it the analyst only understands the defined metrics, and the planner uses simple rules.
- **Each question stands alone:** there is no conversation memory, so follow-ups such as "what about the North?" are not understood.
- **Accounts:** there is no password reset, account deletion, login lockout or SSO yet; the first admin is created from the command line.
- The forecast is a trend only (no seasonality) and is low confidence on short or noisy history.
- Lineage records the dataset, source, region limit and request ID per answer; it is not a full lineage graph.
