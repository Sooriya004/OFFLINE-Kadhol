from collections import defaultdict, deque
import threading
import time
from typing import Callable

from fastapi import HTTPException, Request, status

from app.core.config import get_settings


class SlidingWindowRateLimiter:
    def __init__(self) -> None:
        self._hits: dict[str, deque[float]] = defaultdict(deque)
        self._lock = threading.Lock()

    def check(self, key: str, max_requests: int, window_seconds: int) -> None:
        now = time.monotonic()
        cutoff = now - window_seconds
        with self._lock:
            q = self._hits[key]
            while q and q[0] < cutoff:
                q.popleft()
            if len(q) >= max_requests:
                raise HTTPException(
                    status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                    detail="Too many requests. Please slow down and try again shortly.",
                )
            q.append(now)

    def reset(self) -> None:
        with self._lock:
            self._hits.clear()


rate_limiter = SlidingWindowRateLimiter()


def limit_requests(bucket: str, max_requests: int = 30, window_seconds: int = 60) -> Callable[[Request], None]:
    def dependency(request: Request) -> None:
        settings = get_settings()
        if settings.ENVIRONMENT == "test":
            return
        client_host = request.client.host if request.client else "unknown"
        key = f"{bucket}:{client_host}"
        rate_limiter.check(key, max_requests=max_requests, window_seconds=window_seconds)

    return dependency
