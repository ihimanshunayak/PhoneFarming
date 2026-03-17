"""
PhoneFarming - System Routes (T055)

REST endpoints for system info, health, and config.
"""

from __future__ import annotations

import logging
import time

from fastapi import APIRouter

from src.api.schemas import SystemInfoResponse

router = APIRouter()
logger = logging.getLogger(__name__)

_start_time = time.time()


@router.get("/info", response_model=SystemInfoResponse)
async def system_info():
    """Get system information."""
    from src.api.dependencies import (
        get_task_queue,
        get_worker_pool,
        get_ws_manager,
        get_device_discovery,
    )

    queue = get_task_queue()
    pool = get_worker_pool()
    ws = get_ws_manager()
    discovery = get_device_discovery()
    devices = discovery.scan()

    return SystemInfoResponse(
        uptime=time.time() - _start_time,
        devices=len(devices),
        workers=pool.worker_count,
        queue_size=queue.size,
        websocket_connections=ws.connection_count if ws else 0,
    )


@router.get("/health")
async def health_check():
    """System health check."""
    return {
        "status": "ok",
        "uptime": time.time() - _start_time,
    }


@router.post("/purge")
async def purge_completed(older_than: int = 3600):
    """Purge completed tasks older than N seconds."""
    from src.api.dependencies import get_task_queue

    queue = get_task_queue()
    count = queue.purge_completed(older_than)
    return {"purged": count}


@router.get("/config")
async def get_config():
    """Get current configuration (non-sensitive)."""
    from src.core.config import load_config

    config = load_config()
    return {
        "adb_host": config.adb_host,
        "adb_port": config.adb_port,
        "api_host": config.api_host,
        "api_port": config.api_port,
        "worker_max_concurrent": config.max_workers,
        "vision_confidence": config.template_match_threshold,
        "log_level": config.log_level,
    }
