"""
PhoneFarming - Rate Limiter Middleware (T080)

In-memory sliding-window rate limiter for FastAPI.
Limits requests per IP to prevent abuse.
"""

from __future__ import annotations

import logging
import time
from collections import defaultdict
from typing import Dict, List

from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import JSONResponse

logger = logging.getLogger(__name__)


class RateLimiterMiddleware(BaseHTTPMiddleware):
    """
    Sliding-window rate limiter middleware.

    Args:
        app: The ASGI application.
        max_requests: Maximum requests allowed per window.
        window_seconds: Time window in seconds.
        exempt_paths: Paths that skip rate limiting.

    Usage:
        app.add_middleware(
            RateLimiterMiddleware,
            max_requests=100,
            window_seconds=60,
        )
    """

    EXEMPT_PATHS = {"/health", "/metrics", "/docs", "/openapi.json", "/redoc"}

    def __init__(
        self,
        app,
        max_requests: int = 100,
        window_seconds: int = 60,
        exempt_paths: set[str] | None = None,
    ):
        super().__init__(app)
        self._max_requests = max_requests
        self._window = window_seconds
        self._requests: Dict[str, List[float]] = defaultdict(list)
        self._exempt = exempt_paths or self.EXEMPT_PATHS

    def _get_client_ip(self, request: Request) -> str:
        """Extract client IP from request."""
        forwarded = request.headers.get("x-forwarded-for")
        if forwarded:
            return forwarded.split(",")[0].strip()
        return request.client.host if request.client else "unknown"

    def _clean_old_requests(self, ip: str, now: float) -> None:
        """Remove timestamps outside the current window."""
        cutoff = now - self._window
        self._requests[ip] = [
            ts for ts in self._requests[ip] if ts > cutoff
        ]

    def _is_rate_limited(self, ip: str) -> bool:
        """Check if an IP has exceeded the rate limit."""
        now = time.time()
        self._clean_old_requests(ip, now)

        if len(self._requests[ip]) >= self._max_requests:
            return True

        self._requests[ip].append(now)
        return False

    async def dispatch(self, request: Request, call_next):
        path = request.url.path

        # Skip exempt paths
        if path in self._exempt:
            return await call_next(request)

        ip = self._get_client_ip(request)

        if self._is_rate_limited(ip):
            logger.warning("Rate limit exceeded for IP: %s on %s", ip, path)
            retry_after = self._window
            return JSONResponse(
                status_code=429,
                content={
                    "detail": "Too many requests. Please try again later.",
                    "retry_after": retry_after,
                },
                headers={"Retry-After": str(retry_after)},
            )

        return await call_next(request)
