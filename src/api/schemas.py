"""
PhoneFarming - Pydantic Schemas (T051)

Request/response models for the REST API.
"""

from __future__ import annotations

from typing import Any, Optional
from pydantic import BaseModel, Field


# ── Device Schemas ─────────────────────────────────────────

class DeviceResponse(BaseModel):
    serial: str
    state: str
    model: str = ""
    product: str = ""
    transport_id: str = ""
    connection_type: str = ""  # usb / tcp


class DeviceListResponse(BaseModel):
    devices: list[DeviceResponse]
    total: int


class DeviceConnectRequest(BaseModel):
    host: str = Field(..., description="Device IP address")
    port: int = Field(5555, description="ADB TCP port")


class DeviceHealthResponse(BaseModel):
    serial: str
    is_online: bool
    battery_level: int = -1
    battery_temperature: float = 0.0
    screen_on: bool = False
    current_app: str = ""
    is_healthy: bool = False


# ── Task Schemas ───────────────────────────────────────────

class TaskCreateRequest(BaseModel):
    name: str = Field(..., description="Task name")
    script_path: str = Field("", description="Path to task script JSON")
    package: str = Field("", description="Target app package")
    priority: int = Field(2, ge=0, le=4, description="Priority 0=critical, 4=background")
    payload: dict = Field(default_factory=dict)
    timeout: float = Field(300.0, description="Max execution time in seconds")
    max_retries: int = Field(2, ge=0, le=10)
    tags: list[str] = Field(default_factory=list)


class TaskResponse(BaseModel):
    task_id: str
    name: str
    status: str
    priority: int
    assigned_device: str = ""
    assigned_worker: str = ""
    created_at: float
    started_at: float = 0.0
    completed_at: float = 0.0
    duration: float = 0.0
    retry_count: int = 0
    last_error: str = ""
    tags: list[str] = []


class TaskListResponse(BaseModel):
    tasks: list[TaskResponse]
    total: int


class TaskBatchRequest(BaseModel):
    tasks: list[TaskCreateRequest]


class TaskBatchResponse(BaseModel):
    task_ids: list[str]
    count: int


# ── Worker Schemas ─────────────────────────────────────────

class WorkerResponse(BaseModel):
    worker_id: str
    device_serial: str
    state: str
    current_task: Optional[str] = None
    stats: dict = {}


class WorkerPoolResponse(BaseModel):
    running: bool
    worker_count: int
    idle_workers: int
    busy_workers: int
    total_completed: int
    total_failed: int
    workers: dict = {}


# ── Queue Schemas ──────────────────────────────────────────

class QueueStatsResponse(BaseModel):
    total: int
    queue_size: int
    by_status: dict = {}
    total_enqueued: int = 0


# ── System Schemas ─────────────────────────────────────────

class SystemInfoResponse(BaseModel):
    service: str = "PhoneFarming"
    version: str = "1.0.0"
    uptime: float
    devices: int
    workers: int
    queue_size: int
    websocket_connections: int


class ErrorResponse(BaseModel):
    detail: str
    error_code: str = ""
