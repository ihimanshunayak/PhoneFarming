"""
PhoneFarming - Task Scheduler (T037 / T038 / T039 / T040)

Assigns tasks from queue to available devices.
Handles scheduling strategies, batch scheduling, and periodic tasks.
"""

from __future__ import annotations


import logging
import threading
import time
from typing import Optional

from src.queue.task_models import Task, TaskPriority, TaskStatus
from src.queue.task_queue import InMemoryTaskQueue
from src.device_manager.device_state import DeviceStateManager

logger = logging.getLogger(__name__)


class TaskScheduler:
    """
    Schedule tasks to available devices.

    Usage:
        scheduler = TaskScheduler(queue, device_state_mgr)
        scheduler.start()          # start background loop
        scheduler.schedule_once()   # or do a single pass
        scheduler.stop()
    """

    def __init__(
        self,
        queue: InMemoryTaskQueue,
        device_manager: DeviceStateManager,
        poll_interval: float = 2.0,
    ):
        self._queue = queue
        self._devices = device_manager
        self._poll_interval = poll_interval
        self._running = False
        self._thread: Optional[threading.Thread] = None
        self._on_task_assigned: Optional[callable] = None

    def set_assignment_callback(self, callback: callable) -> None:
        """Set callback for when a task is assigned.

        Callback signature: (task: Task, device_serial: str) -> None
        """
        self._on_task_assigned = callback

    # ── Single-pass scheduling ─────────────────────────────────

    def schedule_once(self) -> int:
        """Run a single scheduling pass.

        Assigns as many tasks as possible to available devices.

        Returns:
            Number of tasks assigned.
        """
        available = self._devices.get_available_devices()
        if not available:
            return 0

        assigned = 0
        for serial in available:
            task = self._queue.dequeue(device_serial=serial)
            if task is None:
                break  # no more tasks

            # Lock the device
            locked = self._devices.lock_device(serial, task.task_id)
            if not locked:
                # Device became unavailable, re-queue
                task.status = TaskStatus.QUEUED
                self._queue.enqueue(task)
                continue

            assigned += 1
            logger.info(
                "Assigned task %s → device %s",
                task.task_id, serial,
            )

            if self._on_task_assigned:
                try:
                    self._on_task_assigned(task, serial)
                except Exception as exc:
                    logger.error("Assignment callback error: %s", exc)

        if assigned > 0:
            logger.info("Scheduling pass: assigned %d task(s)", assigned)

        return assigned

    # ── Background scheduling loop ─────────────────────────────

    def start(self) -> None:
        """Start the background scheduler loop."""
        if self._running:
            logger.warning("Scheduler already running")
            return

        self._running = True
        self._thread = threading.Thread(
            target=self._scheduler_loop,
            name="TaskScheduler",
            daemon=True,
        )
        self._thread.start()
        logger.info("Scheduler started (poll_interval=%.1fs)", self._poll_interval)

    def stop(self) -> None:
        """Stop the background scheduler."""
        self._running = False
        if self._thread:
            self._thread.join(timeout=5)
        logger.info("Scheduler stopped")

    def _scheduler_loop(self) -> None:
        """Background loop: schedule + check timeouts."""
        while self._running:
            try:
                self.schedule_once()
                self._queue.check_timeouts()
            except Exception as exc:
                logger.error("Scheduler error: %s", exc)

            time.sleep(self._poll_interval)

    @property
    def is_running(self) -> bool:
        return self._running

    # ── Convenience methods ────────────────────────────────────

    def submit_task(
        self,
        name: str,
        script_path: str = "",
        package: str = "",
        priority: TaskPriority = TaskPriority.NORMAL,
        payload: Optional[dict] = None,
        timeout: float = 300.0,
        max_retries: int = 2,
        tags: Optional[list[str]] = None,
    ) -> str:
        """Create and enqueue a task in one call.

        Returns:
            Task ID.
        """
        task = Task(
            name=name,
            script_path=script_path,
            package=package,
            priority=priority,
            payload=payload or {},
            timeout=timeout,
            max_retries=max_retries,
            tags=tags or [],
        )
        return self._queue.enqueue(task)

    def submit_batch(
        self,
        tasks_data: list[dict],
    ) -> list[str]:
        """Submit a batch of tasks from dicts.

        Each dict should have: name, script_path, etc.

        Returns:
            List of Task IDs.
        """
        ids = []
        for data in tasks_data:
            tid = self.submit_task(
                name=data.get("name", ""),
                script_path=data.get("script_path", ""),
                package=data.get("package", ""),
                priority=TaskPriority(data.get("priority", 2)),
                payload=data.get("payload", {}),
                timeout=data.get("timeout", 300.0),
                max_retries=data.get("max_retries", 2),
                tags=data.get("tags", []),
            )
            ids.append(tid)
        return ids

    def get_dashboard_data(self) -> dict:
        """Get data for monitoring dashboard."""
        return {
            "queue_stats": self._queue.stats(),
            "device_states": self._devices.get_all_states(),
            "available_devices": len(self._devices.get_available_devices()),
            "busy_devices": len(self._devices.get_busy_devices()),
            "scheduler_running": self._running,
        }
