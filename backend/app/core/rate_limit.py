from collections import defaultdict, deque
import threading
import time
from fastapi import Request

from app.core.config import AUTH_RATE_LIMIT_MAX, AUTH_RATE_LIMIT_WINDOW_SEC
from app.core.exceptions import DomainError


class RateLimitError(DomainError):
    def __init__(self, message: str = "Too many authentication attempts. Please try again shortly."):
        super().__init__(message, status_code=429)


class SlidingWindowRateLimiter:
    def __init__(self, max_requests: int = AUTH_RATE_LIMIT_MAX, window_seconds: int = AUTH_RATE_LIMIT_WINDOW_SEC):
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self._buckets: dict[str, deque[float]] = defaultdict(deque)
        self._lock = threading.Lock()

    def check(self, key: str) -> None:
        now = time.monotonic()
        cutoff = now - self.window_seconds
        with self._lock:
            q = self._buckets[key]
            while q and q[0] < cutoff:
                q.popleft()
            if len(q) >= self.max_requests:
                raise RateLimitError()
            q.append(now)

    def reset(self) -> None:
        with self._lock:
            self._buckets.clear()


auth_rate_limiter = SlidingWindowRateLimiter()


def enforce_auth_rate_limit(request: Request) -> None:
    client_ip = request.client.host if request.client else "unknown"
    auth_rate_limiter.check(f"{client_ip}:{request.url.path}")
