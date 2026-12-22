"""Process-local Prometheus text metrics with bounded route labels."""

from collections import defaultdict
from threading import Lock

_lock = Lock()
_requests: dict[tuple[str, str, int], tuple[int, float]] = defaultdict(lambda: (0, 0.0))


def observe(method: str, route: str, status: int, seconds: float) -> None:
    if method not in {"GET", "POST", "PATCH", "PUT", "DELETE", "OPTIONS", "HEAD"}:
        method = "OTHER"
    with _lock:
        count, duration = _requests[(method, route, status)]
        _requests[(method, route, status)] = (count + 1, duration + seconds)


def render_metrics() -> str:
    lines = [
        "# TYPE saarthi_http_requests_total counter",
        "# TYPE saarthi_http_request_seconds summary",
    ]
    with _lock:
        snapshot = sorted(_requests.items())
    for (method, route, status), (count, duration) in snapshot:
        label = route.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n")
        labels = f'method="{method}",route="{label}",status="{status}"'
        lines.append(f"saarthi_http_requests_total{{{labels}}} {count}")
        lines.append(f"saarthi_http_request_seconds_count{{{labels}}} {count}")
        lines.append(f"saarthi_http_request_seconds_sum{{{labels}}} {duration:.6f}")
    return "\n".join(lines) + "\n"
