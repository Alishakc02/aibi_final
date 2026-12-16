"""Small in-memory request metrics, exposed in the Prometheus text format at /metrics.

No extra dependency: counts and latency are kept per process. They reset when the
backend restarts, which is normal for Prometheus counters.
"""
import threading
import time

BUCKETS = (0.05, 0.1, 0.25, 0.5, 1, 2.5, 5, 10)

_lock = threading.Lock()
_started = time.time()
_requests: dict[tuple[str, str, int], int] = {}
_latency: dict[tuple[str, str], dict] = {}


def record(method: str, path: str, status: int, seconds: float) -> None:
    with _lock:
        _requests[(method, path, status)] = _requests.get((method, path, status), 0) + 1
        h = _latency.setdefault((method, path), {"buckets": [0] * len(BUCKETS), "sum": 0.0, "count": 0})
        h["sum"] += seconds
        h["count"] += 1
        for i, upper in enumerate(BUCKETS):
            if seconds <= upper:
                h["buckets"][i] += 1


def reset() -> None:
    with _lock:
        _requests.clear()
        _latency.clear()


def render() -> str:
    lines = [
        "# HELP aibi_up The backend is running.",
        "# TYPE aibi_up gauge",
        "aibi_up 1",
        "# HELP aibi_uptime_seconds Seconds since the backend started.",
        "# TYPE aibi_uptime_seconds gauge",
        f"aibi_uptime_seconds {time.time() - _started:.0f}",
        "# HELP aibi_http_requests_total HTTP requests by method, route and status.",
        "# TYPE aibi_http_requests_total counter",
    ]
    with _lock:
        for (method, path, status), n in sorted(_requests.items()):
            lines.append(f'aibi_http_requests_total{{method="{method}",path="{path}",status="{status}"}} {n}')
        lines += [
            "# HELP aibi_http_request_duration_seconds Request time in seconds.",
            "# TYPE aibi_http_request_duration_seconds histogram",
        ]
        for (method, path), h in sorted(_latency.items()):
            labels = f'method="{method}",path="{path}"'
            for upper, n in zip(BUCKETS, h["buckets"]):
                lines.append(f'aibi_http_request_duration_seconds_bucket{{{labels},le="{upper}"}} {n}')
            lines.append(f'aibi_http_request_duration_seconds_bucket{{{labels},le="+Inf"}} {h["count"]}')
            lines.append(f'aibi_http_request_duration_seconds_sum{{{labels}}} {h["sum"]:.6f}')
            lines.append(f'aibi_http_request_duration_seconds_count{{{labels}}} {h["count"]}')
    return "\n".join(lines) + "\n"
