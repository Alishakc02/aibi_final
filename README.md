# AIBI Platform

Backend: `cp .env.example .env`, `make install`, `make run` (docs at :8000/docs), `make test`.
Frontend: `cd aibi_ui`, `npm install`, `npm run dev` (http://localhost:3000).

## Status (basic version)
- Done: CSV data, analytics, chart JSON, semantic definitions, analyst (LLM, or keyword fallback without a key), investigation, anomalies, linear forecast, dashboard, PDF/Excel reports, scheduled PDF to disk, request logging, tests, Docker, CI.
- Not done: SSO, RBAC, data permissions, tenant isolation, PII masking, email delivery, full lineage, tracing, multi-step planner, separate agents, pie/line rendering in UI, dashboard filters.
- APP_API_KEY protects the API only; the demo UI does not send it, so leave it empty for the UI.
