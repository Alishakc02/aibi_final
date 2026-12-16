import asyncio
import logging
import secrets
import time
import uuid
from contextlib import asynccontextmanager
from pathlib import Path

import uvicorn
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, PlainTextResponse

from aibi.api import ai_router, auth, data_router
from aibi.service import report_service
from aibi.setting import Settings
from aibi.util import mailer, metrics
from aibi.util.context import allowed_region, request_id

class RequestIdFilter(logging.Filter):
    def filter(self, record):
        record.rid = request_id.get()
        return True


FORMAT = "%(asctime)s [%(rid)s] %(message)s"
logging.basicConfig(level=logging.INFO, format=FORMAT)
for handler in logging.getLogger().handlers:
    handler.addFilter(RequestIdFilter())
audit = logging.getLogger("aibi.audit")
Path("logs").mkdir(exist_ok=True)
file_log = logging.FileHandler("logs/audit.log")
file_log.setFormatter(logging.Formatter(FORMAT))
file_log.addFilter(RequestIdFilter())
audit.addHandler(file_log)


async def scheduled_reports():
    while True:
        await asyncio.sleep(Settings.REPORT_EVERY_HOURS * 3600)
        try:
            Path("reports").mkdir(exist_ok=True)
            pdf = report_service.build("pdf")
            Path(f"reports/sales_{int(time.time())}.pdf").write_bytes(pdf)
            await asyncio.to_thread(mailer.send_report, pdf, "pdf", "sales")
        except Exception:
            audit.exception("scheduled report failed")


@asynccontextmanager
async def lifespan(app: FastAPI):
    task = asyncio.create_task(scheduled_reports()) if Settings.REPORT_EVERY_HOURS > 0 else None
    yield
    if task:
        task.cancel()


app = FastAPI(title="AIBI Platform", lifespan=lifespan)


@app.middleware("http")
async def auth_and_audit(request: Request, call_next):
    rid = uuid.uuid4().hex[:8]
    request_id.set(rid)
    open_path = request.url.path in ("/hc", "/metrics", "/docs", "/openapi.json", "/login") or request.method == "OPTIONS"
    key = request.headers.get("x-api-key", "")
    username, region = "anonymous", None
    auth_on = Settings.AUTH_REQUIRED or bool(Settings.APP_API_KEY)
    request.state.role = None if auth_on else "admin"  # with login switched off (tests only) everything is open
    if auth_on and not open_path:
        has_key = bool(Settings.APP_API_KEY) and secrets.compare_digest(key.encode(), Settings.APP_API_KEY.encode())
        user = None if has_key else auth.current_user(request.headers.get("authorization", "").removeprefix("Bearer "))
        if has_key:
            username, request.state.role = "api-key", "admin"
        elif user:
            username, region, request.state.role = user["username"], user["region"], user["role"]
        else:
            audit.info("user=anonymous %s %s 401", request.method, request.url.path)
            metrics.record(request.method, "unauthorized", 401, 0.0)
            return JSONResponse(status_code=401, content={"error": "Please log in"}, headers={"X-Request-ID": rid})
    allowed_region.set(region)
    start = time.time()
    response = await call_next(request)
    response.headers["X-Request-ID"] = rid
    route = request.scope.get("route")
    metrics.record(request.method, route.path if route else "unmatched", response.status_code, time.time() - start)
    audit.info("user=%s %s %s %s %.0fms", username, request.method, request.url.path, response.status_code, (time.time() - start) * 1000)
    return response


app.add_middleware(CORSMiddleware, allow_origins=["http://localhost:3000"], allow_methods=["*"], allow_headers=["*"],
                   expose_headers=["X-Request-ID"])
app.include_router(auth.router)
app.include_router(data_router.router)
app.include_router(ai_router.router)


@app.exception_handler(ValueError)
def bad_request(request: Request, exc: ValueError):
    return JSONResponse(status_code=400, content={"error": str(exc)})


@app.get("/hc")
def health():
    return {"status": "OK"}


@app.get("/metrics", include_in_schema=False)
def prometheus_metrics():
    return PlainTextResponse(metrics.render(), media_type="text/plain; version=0.0.4")


if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=Settings.API_PORT)
