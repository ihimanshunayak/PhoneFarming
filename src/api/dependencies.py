"""
PhoneFarming - API Dependencies

Singleton accessors for shared application state.
These are lazily initialized and reused across requests.
"""

from __future__ import annotations

import logging
from typing import Optional

from src.adb.adb_client import AdbClient
from src.device_manager.discovery import DeviceDiscovery
from src.device_manager.health_check import HealthChecker
from src.queue.task_queue import InMemoryTaskQueue
from src.worker.worker_pool import WorkerPool
from src.api.websocket_manager import ConnectionManager
from src.core.config import load_config

logger = logging.getLogger(__name__)

# Singletons
_adb_client: Optional[AdbClient] = None
_discovery: Optional[DeviceDiscovery] = None
_health_checker: Optional[HealthChecker] = None
_task_queue: Optional[InMemoryTaskQueue] = None
_worker_pool: Optional[WorkerPool] = None
_ws_manager: Optional[ConnectionManager] = None


def get_adb_client() -> AdbClient:
    global _adb_client
    if _adb_client is None:
        config = load_config()
        _adb_client = AdbClient(host=config.adb_host, port=config.adb_port)
    return _adb_client


def get_device_discovery() -> DeviceDiscovery:
    global _discovery
    if _discovery is None:
        _discovery = DeviceDiscovery(get_adb_client())
    return _discovery


def get_health_checker() -> HealthChecker:
    global _health_checker
    if _health_checker is None:
        _health_checker = HealthChecker(get_adb_client())
    return _health_checker


def get_task_queue() -> InMemoryTaskQueue:
    global _task_queue
    if _task_queue is None:
        _task_queue = InMemoryTaskQueue()
    return _task_queue


def get_worker_pool() -> WorkerPool:
    global _worker_pool
    if _worker_pool is None:
        _worker_pool = WorkerPool(get_adb_client())
    return _worker_pool


def get_ws_manager() -> Optional[ConnectionManager]:
    global _ws_manager
    return _ws_manager


def set_ws_manager(manager: ConnectionManager) -> None:
    global _ws_manager
    _ws_manager = manager
