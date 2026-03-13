"""
PhoneFarming - Worker Pool (T044-T046)

Manages a pool of DeviceWorkers, one per device.
Handles concurrent task execution across multiple devices.
"""

from __future__ import annotations

import logging
import threading
import time
from concurrent.futures import ThreadPoolExecutor, Future
from typing import Optional, Callable

from src.worker.device_worker import DeviceWorker, WorkerState, WorkerStats
from src.queue.task_models import Task
from src.queue.task_queue import InMemoryTaskQueue
from src.adb.adb_client import AdbClient
from src.automation.task_script import TaskExecutionResult
from src.core.exceptions import WorkerError

logger = logging.getLogger(__name__)


class WorkerPool:
    """
    Pool of DeviceWorkers for concurrent task execution.

    Usage:
        pool = WorkerPool(adb_client)
        pool.add_worker("R5CT1234XYZ")
        pool.add_worker("192.168.1.100:5555")
        pool.start(task_queue)   # start consuming tasks
        pool.stop()
    """

    def __init__(
        self,
        adb: AdbClient,
        max_concurrent: int = 0,  # 0 = one per worker
        templates_dir: str = "templates",
    ):
        self._adb = adb
        self._templates_dir = templates_dir
        self._max_concurrent = max_concurrent

        self._workers: dict[str, DeviceWorker] = {}  # serial → worker
        self._executor: Optional[ThreadPoolExecutor] = None
        self._futures: dict[str, Future] = {}  # task_id → future

        self._running = False
        self._consume_thread: Optional[threading.Thread] = None
        self._lock = threading.Lock()

        # Callbacks
        self._on_task_complete: Optional[Callable] = None
        self._on_task_fail: Optional[Callable] = None

    # ── Worker Management ──────────────────────────────────────

    def add_worker(self, device_serial: str, worker_id: str = "") -> DeviceWorker:
        """Add a worker for a device.

        Args:
            device_serial: Device serial number.
            worker_id: Optional worker ID.

        Returns:
            The created DeviceWorker.
        """
        if device_serial in self._workers:
            logger.warning("Worker already exists for device %s", device_serial)
            return self._workers[device_serial]

        worker = DeviceWorker(
            adb=self._adb,
            device_serial=device_serial,
            worker_id=worker_id,
            templates_dir=self._templates_dir,
        )

        # Wire up callbacks
        worker.set_callbacks(
            on_complete=self._handle_task_complete,
            on_fail=self._handle_task_fail,
        )

        self._workers[device_serial] = worker
        logger.info(
            "Added worker %s for device %s (pool size=%d)",
            worker.worker_id, device_serial, len(self._workers),
        )
        return worker

    def remove_worker(self, device_serial: str) -> None:
        """Remove a worker from the pool."""
        worker = self._workers.pop(device_serial, None)
        if worker:
            worker.shutdown()
            logger.info("Removed worker for device %s", device_serial)

    def get_worker(self, device_serial: str) -> Optional[DeviceWorker]:
        """Get worker by device serial."""
        return self._workers.get(device_serial)

    # ── Task Dispatch ──────────────────────────────────────────

    def dispatch(self, task: Task, device_serial: str) -> Future:
        """Dispatch a task to a specific device worker.

        Args:
            task: Task to execute.
            device_serial: Target device.

        Returns:
            Future for the task result.
        """
        worker = self._workers.get(device_serial)
        if worker is None:
            raise WorkerError(f"No worker for device {device_serial}")

        if not worker.is_idle:
            raise WorkerError(f"Worker {worker.worker_id} is busy")

        if self._executor is None:
            max_workers = self._max_concurrent or len(self._workers)
            self._executor = ThreadPoolExecutor(
                max_workers=max(max_workers, 1),
                thread_name_prefix="WorkerPool",
            )

        future = self._executor.submit(worker.execute, task)
        self._futures[task.task_id] = future

        logger.info(
            "Dispatched task %s → worker %s (device %s)",
            task.task_id, worker.worker_id, device_serial,
        )
        return future

    # ── Queue Consumer Loop ────────────────────────────────────

    def start(self, queue: InMemoryTaskQueue, poll_interval: float = 2.0) -> None:
        """Start consuming tasks from the queue.

        Args:
            queue: Task queue to consume from.
            poll_interval: Seconds between queue polls.
        """
        if self._running:
            logger.warning("Worker pool already running")
            return

        self._running = True
        max_workers = self._max_concurrent or len(self._workers)
        self._executor = ThreadPoolExecutor(
            max_workers=max(max_workers, 1),
            thread_name_prefix="WorkerPool",
        )

        self._consume_thread = threading.Thread(
            target=self._consume_loop,
            args=(queue, poll_interval),
            name="WorkerPool-Consumer",
            daemon=True,
        )
        self._consume_thread.start()
        logger.info("Worker pool started with %d worker(s)", len(self._workers))

    def stop(self) -> None:
        """Stop the pool and all workers."""
        self._running = False

        if self._consume_thread:
            self._consume_thread.join(timeout=5)

        for serial, worker in self._workers.items():
            try:
                worker.shutdown()
            except Exception as exc:
                logger.error("Error shutting down worker %s: %s", serial, exc)

        if self._executor:
            self._executor.shutdown(wait=True, cancel_futures=False)
            self._executor = None

        logger.info("Worker pool stopped")

    def _consume_loop(self, queue: InMemoryTaskQueue, poll_interval: float) -> None:
        """Background loop: grab tasks and dispatch to idle workers."""
        while self._running:
            try:
                idle_workers = [
                    (serial, w) for serial, w in self._workers.items()
                    if w.is_idle
                ]

                if not idle_workers:
                    time.sleep(poll_interval)
                    continue

                for serial, worker in idle_workers:
                    task = queue.dequeue(
                        device_serial=serial,
                        worker_id=worker.worker_id,
                    )
                    if task is None:
                        break  # no more tasks

                    # Health check before execution
                    if not worker.check_device_health():
                        logger.warning(
                            "Device %s unhealthy, re-queuing task %s",
                            serial, task.task_id,
                        )
                        queue.fail(task.task_id, "Device unhealthy")
                        continue

                    self._executor.submit(worker.execute, task)

            except Exception as exc:
                logger.error("Consumer loop error: %s", exc)

            time.sleep(poll_interval)

    # ── Callbacks ──────────────────────────────────────────────

    def set_callbacks(
        self,
        on_complete: Optional[Callable] = None,
        on_fail: Optional[Callable] = None,
    ) -> None:
        self._on_task_complete = on_complete
        self._on_task_fail = on_fail

    def _handle_task_complete(self, task: Task, result: TaskExecutionResult) -> None:
        if self._on_task_complete:
            try:
                self._on_task_complete(task, result)
            except Exception as exc:
                logger.error("Task complete callback error: %s", exc)

    def _handle_task_fail(self, task: Task, result: TaskExecutionResult) -> None:
        if self._on_task_fail:
            try:
                self._on_task_fail(task, result)
            except Exception as exc:
                logger.error("Task fail callback error: %s", exc)

    # ── Status ─────────────────────────────────────────────────

    def get_status(self) -> dict:
        """Get pool-wide status."""
        workers_status = {}
        total_completed = 0
        total_failed = 0

        for serial, worker in self._workers.items():
            workers_status[serial] = worker.get_status()
            total_completed += worker.stats.tasks_completed
            total_failed += worker.stats.tasks_failed

        return {
            "running": self._running,
            "worker_count": len(self._workers),
            "idle_workers": sum(1 for w in self._workers.values() if w.is_idle),
            "busy_workers": sum(1 for w in self._workers.values() if w.is_running),
            "total_completed": total_completed,
            "total_failed": total_failed,
            "workers": workers_status,
        }

    @property
    def worker_count(self) -> int:
        return len(self._workers)

    @property
    def idle_count(self) -> int:
        return sum(1 for w in self._workers.values() if w.is_idle)

    @property
    def is_running(self) -> bool:
        return self._running

    def __len__(self) -> int:
        return len(self._workers)

    def __repr__(self) -> str:
        return f"WorkerPool(workers={len(self._workers)}, running={self._running})"
