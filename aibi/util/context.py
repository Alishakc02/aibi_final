from contextvars import ContextVar

# region the current user is limited to; None means no limit
allowed_region: ContextVar[str | None] = ContextVar("allowed_region", default=None)
