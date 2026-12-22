"""Bounded process-local request protection. Deploy a shared gateway for fleet limits."""

from collections import OrderedDict
from threading import Lock
from time import monotonic

from starlette.responses import JSONResponse
from starlette.types import ASGIApp, Receive, Scope, Send


class ApiTrafficMiddleware:
    def __init__(self, app: ASGIApp, *, requests_per_minute: int, max_concurrent: int) -> None:
        self.app = app
        self.rate = requests_per_minute
        self.max_concurrent = max_concurrent
        self._lock = Lock()
        self._buckets: OrderedDict[str, tuple[float, float]] = OrderedDict()
        self._inflight = 0

    def _acquire(self, client: str) -> bool:
        now = monotonic()
        with self._lock:
            if self._inflight >= self.max_concurrent:
                return False
            tokens, previous = self._buckets.pop(client, (float(self.rate), now))
            tokens = min(float(self.rate), tokens + (now - previous) * self.rate / 60)
            allowed = tokens >= 1
            self._buckets[client] = (tokens - 1 if allowed else tokens, now)
            if len(self._buckets) > 10000:
                self._buckets.popitem(last=False)
            if allowed:
                self._inflight += 1
            return allowed

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http" or not scope["path"].startswith("/api/"):
            await self.app(scope, receive, send)
            return
        client = scope.get("client")
        if not self._acquire(client[0] if client else "unknown"):
            response = JSONResponse(
                {"error": {"code": "rate_limited", "message": "Please try again shortly."}},
                status_code=429,
                headers={"Retry-After": "2", "Cache-Control": "no-store"},
            )
            await response(scope, receive, send)
            return
        try:
            await self.app(scope, receive, send)
        finally:
            with self._lock:
                self._inflight -= 1
