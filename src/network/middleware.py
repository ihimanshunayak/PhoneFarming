"""
PhoneFarming - FastAPI Auth Middleware (T059)

Request authentication via JWT or API key.
"""

from __future__ import annotations

import logging
from typing import Optional

from fastapi import Request, HTTPException
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from starlette.middleware.base import BaseHTTPMiddleware

from src.network.auth import JWTManager, APIKeyManager, AuthenticationError

logger = logging.getLogger(__name__)


class AuthMiddleware(BaseHTTPMiddleware):
    """
    Middleware that authenticates requests using JWT or API key.

    Skips authentication for:
        - /health
        - /docs, /openapi.json, /redoc
        - WebSocket upgrade requests
    """

    SKIP_PATHS = {"/health", "/docs", "/openapi.json", "/redoc"}

    def __init__(self, app, jwt_manager: JWTManager, api_key_manager: APIKeyManager):
        super().__init__(app)
        self._jwt = jwt_manager
        self._api_keys = api_key_manager

    async def dispatch(self, request: Request, call_next):
        path = request.url.path

        # Skip auth for exempt paths
        if path in self.SKIP_PATHS or path.startswith("/docs"):
            return await call_next(request)

        # Skip auth for WebSocket upgrade
        if request.headers.get("upgrade", "").lower() == "websocket":
            return await call_next(request)

        # Try Bearer token (JWT)
        auth_header = request.headers.get("authorization", "")
        if auth_header.startswith("Bearer "):
            token = auth_header[7:]
            try:
                payload = self._jwt.verify_token(token)
                request.state.user = payload.sub
                request.state.role = payload.role
                return await call_next(request)
            except AuthenticationError as exc:
                raise HTTPException(status_code=401, detail=str(exc))

        # Try API key header
        api_key = request.headers.get("x-api-key", "")
        if api_key:
            meta = self._api_keys.validate(api_key)
            if meta:
                request.state.user = meta["name"]
                request.state.role = meta["role"]
                return await call_next(request)
            raise HTTPException(status_code=401, detail="Invalid API key")

        # No credentials provided
        raise HTTPException(
            status_code=401,
            detail="Missing authentication. Use Bearer token or X-API-Key header.",
        )
