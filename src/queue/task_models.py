"""
PhoneFarming - Task Models (T033)

Data models for task queue items — priority, status, payload.
"""

from __future__ import annotations

import time
import uuid
from dataclasses import dataclass, field
from enum import Enum, IntEnum
from typing import Any, Optional


class TaskPriority(IntEnum):
    """Task priority levels (lower number = higher priority)."""
    CRITICAL = 0
    HIGH = 1
    NORMAL = 2
    LOW = 3
    BACKGROUND = 4


class TaskStatus(str, Enum):
    """Task lifecycle status."""
    PENDING = "pending"
    QUEUED = "queued"
    ASSIGNED = "assigned"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    RETRYING = "retrying"
    CANCELLED = "cancelled"
    TIMEOUT = "timeout"


@dataclass
class Task:
    """A single task to be executed on a device."""

    # Identity
    task_id: str = field(default_factory=lambda: f"TSK-{uuid.uuid4().hex[:8]}")
    name: str = ""
    description: str = ""

    # Execution
    script_path: str = ""          # path to task script JSON
    package: str = ""              # target app
    payload: dict = field(default_factory=dict)  # extra params

    # Scheduling
    priority: TaskPriority = TaskPriority.NORMAL
    status: TaskStatus = TaskStatus.PENDING

    # Assignment
    assigned_device: str = ""      # device serial
    assigned_worker: str = ""      # worker ID

    # Timing
    created_at: float = field(default_factory=time.time)
    started_at: float = 0.0
    completed_at: float = 0.0
    timeout: float = 300.0         # max execution time in seconds

    # Retry
    max_retries: int = 2
    retry_count: int = 0
    last_error: str = ""

    # Dependencies
    depends_on: list[str] = field(default_factory=list)  # task IDs
    tags: list[str] = field(default_factory=list)

    @property
    def is_terminal(self) -> bool:
        """True if task is in a final state."""
        return self.status in (
            TaskStatus.COMPLETED,
            TaskStatus.FAILED,
            TaskStatus.CANCELLED,
            TaskStatus.TIMEOUT,
        )

    @property
    def is_runnable(self) -> bool:
        """True if task can be picked up for execution."""
        return self.status in (TaskStatus.PENDING, TaskStatus.QUEUED, TaskStatus.RETRYING)

    @property
    def duration(self) -> float:
        """Execution duration in seconds."""
        if self.started_at == 0:
            return 0
        end = self.completed_at if self.completed_at > 0 else time.time()
        return end - self.started_at

    @property
    def is_timed_out(self) -> bool:
        if self.started_at == 0 or self.timeout <= 0:
            return False
        return (time.time() - self.started_at) > self.timeout

    def can_retry(self) -> bool:
        return self.retry_count < self.max_retries

    def mark_queued(self) -> None:
        self.status = TaskStatus.QUEUED

    def mark_assigned(self, device: str, worker: str = "") -> None:
        self.status = TaskStatus.ASSIGNED
        self.assigned_device = device
        self.assigned_worker = worker

    def mark_running(self) -> None:
        self.status = TaskStatus.RUNNING
        self.started_at = time.time()

    def mark_completed(self) -> None:
        self.status = TaskStatus.COMPLETED
        self.completed_at = time.time()

    def mark_failed(self, error: str = "") -> None:
        self.status = TaskStatus.FAILED
        self.last_error = error
        self.completed_at = time.time()

    def mark_retrying(self) -> None:
        self.status = TaskStatus.RETRYING
        self.retry_count += 1

    def mark_cancelled(self) -> None:
        self.status = TaskStatus.CANCELLED
        self.completed_at = time.time()

    def mark_timeout(self) -> None:
        self.status = TaskStatus.TIMEOUT
        self.completed_at = time.time()
        self.last_error = f"Task timed out after {self.timeout}s"

    def to_dict(self) -> dict:
        return {
            "task_id": self.task_id,
            "name": self.name,
            "description": self.description,
            "script_path": self.script_path,
            "package": self.package,
            "payload": self.payload,
            "priority": self.priority.value,
            "status": self.status.value,
            "assigned_device": self.assigned_device,
            "assigned_worker": self.assigned_worker,
            "created_at": self.created_at,
            "started_at": self.started_at,
            "completed_at": self.completed_at,
            "timeout": self.timeout,
            "max_retries": self.max_retries,
            "retry_count": self.retry_count,
            "last_error": self.last_error,
            "depends_on": self.depends_on,
            "tags": self.tags,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Task":
        return cls(
            task_id=data.get("task_id", ""),
            name=data.get("name", ""),
            description=data.get("description", ""),
            script_path=data.get("script_path", ""),
            package=data.get("package", ""),
            payload=data.get("payload", {}),
            priority=TaskPriority(data.get("priority", 2)),
            status=TaskStatus(data.get("status", "pending")),
            assigned_device=data.get("assigned_device", ""),
            assigned_worker=data.get("assigned_worker", ""),
            created_at=data.get("created_at", time.time()),
            started_at=data.get("started_at", 0.0),
            completed_at=data.get("completed_at", 0.0),
            timeout=data.get("timeout", 300.0),
            max_retries=data.get("max_retries", 2),
            retry_count=data.get("retry_count", 0),
            last_error=data.get("last_error", ""),
            depends_on=data.get("depends_on", []),
            tags=data.get("tags", []),
        )
