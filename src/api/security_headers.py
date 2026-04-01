"""
PhoneFarming - Security Headers Middleware (T080)

Adds security headers to all responses for production hardening.
"""

from __future__ import annotations

import logging

from fastapi import Request
from starlette.middleware.base import BaseHTTPMiddleware

logger = logging.getLogger(__name__)


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    """
    Middleware that adds standard security headers to every response.

    Headers added:
        - X-Content-Type-Options: nosniff
        - X-Frame-Options: DENY
        - X-XSS-Protection: 1; mode=block
        - Strict-Transport-Security (HSTS)
        - Content-Security-Policy
        - Referrer-Policy: strict-origin-when-cross-origin
        - Permissions-Policy
        - Cache-Control (for API responses)

    Usage:
        app.add_middleware(SecurityHeadersMiddleware)
    """

    SECURITY_HEADERS = {
        "X-Content-Type-Options": "nosniff",
        "X-Frame-Options": "DENY",
        "X-XSS-Protection": "1; mode=block",
        "Strict-Transport-Security": "max-age=31536000; includeSubDomains",
        "Content-Security-Policy": (
            "default-src 'self'; "
            "script-src 'self' 'unsafe-inline'; "
            "style-src 'self' 'unsafe-inline'; "
            "img-src 'self' data:; "
            "connect-src 'self' ws: wss:; "
            "font-src 'self'; "
            "frame-ancestors 'none'"
        ),
        "Referrer-Policy": "strict-origin-when-cross-origin",
        "Permissions-Policy": (
            "camera=(), microphone=(), geolocation=(), "
            "payment=(), usb=(), magnetometer=()"
        ),
    }

    API_CACHE_CONTROL = "no-store, no-cache, must-revalidate, max-age=0"

    async def dispatch(self, request: Request, call_next):
        response = await call_next(request)

        # Add security headers
        for header, value in self.SECURITY_HEADERS.items():
            response.headers[header] = value

        # API responses should not be cached
        path = request.url.path
        if path.startswith("/api/") or path == "/health" or path == "/metrics":
            response.headers["Cache-Control"] = self.API_CACHE_CONTROL
            response.headers["Pragma"] = "no-cache"

        return response
