"""
PhoneFarming - Worker Node (T041-T043)

Executes tasks on assigned Android devices.
Each worker controls one device and processes tasks from the queue.
"""

from __future__ import annotations

import logging
import threading
import time
import uuid
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Callable, Optional

from src.queue.task_models import Task, TaskStatus
from src.automation.task_script import TaskScriptEngine, TaskScript, TaskExecutionResult
from src.adb.adb_client import AdbClient
from src.automation.human_behavior import HumanBehavior
from src.core.exceptions import WorkerError

logger = logging.getLogger(__name__)


class WorkerState(str, Enum):
    IDLE = "idle"
    RUNNING = "running"
    STOPPING = "stopping"
    STOPPED = "stopped"
    ERROR = "error"


@dataclass
class WorkerStats:
    """Runtime statistics for a worker."""
    tasks_completed: int = 0
    tasks_failed: int = 0
    total_runtime: float = 0.0
    last_task_duration: float = 0.0
    last_task_id: str = ""
    started_at: float = 0.0
    errors: list[str] = field(default_factory=list)

    @property
    def success_rate(self) -> float:
        total = self.tasks_completed + self.tasks_failed
        return (self.tasks_completed / total * 100) if total > 0 else 0.0


class DeviceWorker:
    """
    Worker that executes tasks on a single Android device.

    Usage:
        worker = DeviceWorker(adb_client, device_serial="R5CT1234XYZ")
        result = worker.execute(task)
        worker.shutdown()
    """

    def __init__(
        self,
        adb: AdbClient,
        device_serial: str,
        worker_id: str = "",
        templates_dir: str = "templates",
    ):
        self.worker_id = worker_id or f"WRK-{uuid.uuid4().hex[:6]}"
        self.device_serial = device_serial
        self.state = WorkerState.IDLE
        self.stats = WorkerStats()

        # Core components
        self._adb = adb
        self._behavior = HumanBehavior()
        self._engine = TaskScriptEngine(device_serial, template_dir=templates_dir)

        # Current task
        self._current_task: Optional[Task] = None
        self._lock = threading.Lock()

        # Callbacks
        self._on_task_complete: Optional[Callable] = None
        self._on_task_fail: Optional[Callable] = None

        logger.info("Worker %s initialized for device %s", self.worker_id, device_serial)

    def set_callbacks(
        self,
        on_complete: Optional[Callable] = None,
        on_fail: Optional[Callable] = None,
    ) -> None:
        """Set completion/failure callbacks."""
        self._on_task_complete = on_complete
        self._on_task_fail = on_fail

    # ── Task Execution ─────────────────────────────────────────

    def execute(self, task: Task) -> TaskExecutionResult:
        """Execute a task on the assigned device.

        Args:
            task: Task to execute.

        Returns:
            TaskExecutionResult with success/failure details.
        """
        with self._lock:
            if self.state == WorkerState.RUNNING:
                raise WorkerError(f"Worker {self.worker_id} is already running a task")
            self.state = WorkerState.RUNNING
            self._current_task = task

        task.mark_running()
        start_time = time.time()

        logger.info(
            "Worker %s executing task %s on device %s",
            self.worker_id, task.task_id, self.device_serial,
        )

        try:
            # Human-like pre-delay
            self._behavior.random_wait(0.5, 1.5)

            # Load and execute the task script
            script = TaskScript.from_json(task.script_path)
            result = self._engine.execute(script)

            duration = time.time() - start_time

            if result.success:
                task.mark_completed()
                self.stats.tasks_completed += 1
                logger.info(
                    "Task %s completed in %.1fs (%d/%d steps)",
                    task.task_id, duration,
                    result.completed_steps, result.total_steps,
                )

                if self._on_task_complete:
                    self._on_task_complete(task, result)
            else:
                task.mark_failed(result.error or "Unknown error")
                self.stats.tasks_failed += 1
                self.stats.errors.append(f"{task.task_id}: {result.error}")
                logger.error(
                    "Task %s failed after %.1fs: %s",
                    task.task_id, duration, result.error,
                )

                if self._on_task_fail:
                    self._on_task_fail(task, result)

            self.stats.last_task_duration = duration
            self.stats.last_task_id = task.task_id
            self.stats.total_runtime += duration

            return result

        except Exception as exc:
            duration = time.time() - start_time
            error_msg = str(exc)
            task.mark_failed(error_msg)
            self.stats.tasks_failed += 1
            self.stats.errors.append(f"{task.task_id}: {error_msg}")
            logger.exception("Worker %s error during task %s", self.worker_id, task.task_id)

            if self._on_task_fail:
                self._on_task_fail(task, TaskExecutionResult(
                    task_name=task.name,
                    serial=self.device_serial,
                    success=False,
                    total_steps=0,
                    completed_steps=0,
                    failed_steps=0,
                    skipped_steps=0,
                    duration=duration,
                    error=error_msg,
                ))

            return TaskExecutionResult(
                task_name=task.name,
                serial=self.device_serial,
                success=False,
                total_steps=0,
                completed_steps=0,
                failed_steps=0,
                skipped_steps=0,
                duration=duration,
                error=error_msg,
            )

        finally:
            with self._lock:
                self.state = WorkerState.IDLE
                self._current_task = None

    # ── Device Health ──────────────────────────────────────────

    def check_device_health(self) -> bool:
        """Quick device health check before task execution."""
        try:
            devices = self._adb.list_devices()
            for dev in devices:
                if dev.serial == self.device_serial and dev.state == "device":
                    return True
            return False
        except Exception as exc:
            logger.warning("Device health check failed: %s", exc)
            return False

    # ── Status ─────────────────────────────────────────────────

    @property
    def is_idle(self) -> bool:
        return self.state == WorkerState.IDLE

    @property
    def is_running(self) -> bool:
        return self.state == WorkerState.RUNNING

    @property
    def current_task(self) -> Optional[Task]:
        return self._current_task

    def get_status(self) -> dict:
        """Get worker status snapshot."""
        return {
            "worker_id": self.worker_id,
            "device_serial": self.device_serial,
            "state": self.state.value,
            "current_task": self._current_task.task_id if self._current_task else None,
            "stats": {
                "completed": self.stats.tasks_completed,
                "failed": self.stats.tasks_failed,
                "success_rate": f"{self.stats.success_rate:.1f}%",
                "total_runtime": f"{self.stats.total_runtime:.1f}s",
                "last_duration": f"{self.stats.last_task_duration:.1f}s",
            },
        }

    def shutdown(self) -> None:
        """Gracefully shut down the worker."""
        self.state = WorkerState.STOPPING
        logger.info("Worker %s shutting down", self.worker_id)
        # Wait for current task to finish
        while self._current_task is not None:
            time.sleep(0.5)
        self.state = WorkerState.STOPPED

    def __repr__(self) -> str:
        return f"DeviceWorker({self.worker_id}, device={self.device_serial}, state={self.state.value})"
