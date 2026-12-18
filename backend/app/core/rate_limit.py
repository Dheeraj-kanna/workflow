import time
from collections import defaultdict, deque

from fastapi import HTTPException, Request, status


class SlidingWindowRateLimiter:
    """In-memory sliding window rate limiter keyed by client IP + route bucket."""

    def __init__(self, max_requests: int = 60, window_seconds: int = 60) -> None:
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self._buckets: dict[str, deque[float]] = defaultdict(deque)

    def check(self, key: str) -> None:
        now = time.monotonic()
        cutoff = now - self.window_seconds
        bucket = self._buckets[key]
        while bucket and bucket[0] < cutoff:
            bucket.popleft()
        if len(bucket) >= self.max_requests:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Rate limit exceeded. Please slow down and try again shortly.",
            )
        bucket.append(now)


chat_rate_limiter = SlidingWindowRateLimiter(max_requests=40, window_seconds=60)
auth_rate_limiter = SlidingWindowRateLimiter(max_requests=25, window_seconds=60)


def rate_limit_dependency(limiter: SlidingWindowRateLimiter):
    async def _dependency(request: Request) -> None:
        client_ip = request.client.host if request.client else "unknown"
        limiter.check(f"{client_ip}:{request.url.path}")

    return _dependency
