"""
PhoneFarming - FastAPI Application (T048-T049)

Master Controller REST API + WebSocket.
Central server for managing devices, tasks, and workers.
"""

from __future__ import annotations

import logging
from pathlib import Path
from contextlib import asynccontextmanager
from typing import Optional

from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException, Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles

from src.api.routes import devices, tasks, workers, system
from src.api.websocket_manager import ConnectionManager
from src.api.dependencies import set_ws_manager
from src.api.rate_limiter import RateLimiterMiddleware
from src.api.security_headers import SecurityHeadersMiddleware
from src.core.config import load_config
from src.monitoring.metrics import create_metrics_routes

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application startup/shutdown lifecycle."""
    config = load_config()
    logger.info("PhoneFarming Master Controller starting...")
    logger.info("API: http://%s:%d", config.api_host, config.api_port)

    # Store shared state
    app.state.config = config
    app.state.ws_manager = ConnectionManager()
    set_ws_manager(app.state.ws_manager)

    yield

    logger.info("PhoneFarming Master Controller shutting down...")


def create_app() -> FastAPI:
    """Create and configure the FastAPI application."""
    app = FastAPI(
        title="PhoneFarming Master Controller",
        description="Scalable Android Device Farm Automation API",
        version="1.0.0",
        lifespan=lifespan,
    )

    # CORS
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Security headers (T080)
    app.add_middleware(SecurityHeadersMiddleware)

    # Rate limiting (T080) — 100 requests per minute per IP
    app.add_middleware(
        RateLimiterMiddleware,
        max_requests=100,
        window_seconds=60,
    )

    # Register routers
    app.include_router(devices.router, prefix="/api/v1/devices", tags=["Devices"])
    app.include_router(tasks.router, prefix="/api/v1/tasks", tags=["Tasks"])
    app.include_router(workers.router, prefix="/api/v1/workers", tags=["Workers"])
    app.include_router(system.router, prefix="/api/v1/system", tags=["System"])

    # Prometheus metrics endpoint (T071)
    create_metrics_routes(app)

    # Dashboard static hosting
    dashboard_dir = Path(__file__).resolve().parents[1] / "dashboard"
    if dashboard_dir.exists():
        app.mount("/dashboard", StaticFiles(directory=str(dashboard_dir), html=True), name="dashboard")

        @app.get("/", include_in_schema=False)
        async def dashboard_root():
            return RedirectResponse(url="/dashboard/")

    # WebSocket endpoint
    @app.websocket("/ws")
    async def websocket_endpoint(websocket: WebSocket):
        manager: ConnectionManager = app.state.ws_manager
        await manager.connect(websocket)
        try:
            while True:
                data = await websocket.receive_json()
                # Handle incoming WS messages (subscribe to events, etc.)
                msg_type = data.get("type", "")
                if msg_type == "ping":
                    await websocket.send_json({"type": "pong"})
                elif msg_type == "subscribe":
                    channel = data.get("channel", "all")
                    manager.subscribe(websocket, channel)
                    await websocket.send_json({
                        "type": "subscribed",
                        "channel": channel,
                    })
        except WebSocketDisconnect:
            manager.disconnect(websocket)

    # Health check
    @app.get("/health")
    async def health():
        return {"status": "ok", "service": "PhoneFarming"}

    return app


# Application instance
app = create_app()
