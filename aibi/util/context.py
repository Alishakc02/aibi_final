from contextvars import ContextVar

# region the current user is limited to; None means no limit
allowed_region: ContextVar[str | None] = ContextVar("allowed_region", default=None)

# short id that ties together every log line and answer of one request
request_id: ContextVar[str] = ContextVar("request_id", default="-")
