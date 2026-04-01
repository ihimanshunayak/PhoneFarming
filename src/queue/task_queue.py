"""
PhoneFarming - Task Queue (T034 / T035 / T036)

In-memory priority queue with Redis-like API.
Supports priority ordering, FIFO within same priority, and dequeue.

Falls back to in-memory queue when Redis is not available.
"""

from __future__ import annotations

import heapq
import json
import logging
import threading
import time
from typing import Optional

from src.queue.task_models import Task, TaskPriority, TaskStatus
from src.core.exceptions import TaskNotFoundError, TaskQueueError

logger = logging.getLogger(__name__)


class InMemoryTaskQueue:
    """
    Thread-safe, priority-based in-memory task queue.

    Usage:
        queue = InMemoryTaskQueue()
        queue.enqueue(task)
        task = queue.dequeue()
        queue.complete(task.task_id)
    """

    def __init__(self):
        self._heap: list[tuple[int, float, str]] = []  # (priority, timestamp, task_id)
        self._tasks: dict[str, Task] = {}
        self._lock = threading.Lock()
        self._counter = 0

    def enqueue(self, task: Task) -> str:
        """Add a task to the queue.

        Args:
            task: Task object.

        Returns:
            Task ID.
        """
        with self._lock:
            task.mark_queued()
            self._tasks[task.task_id] = task
            heapq.heappush(
                self._heap,
                (task.priority.value, task.created_at, task.task_id),
            )
            self._counter += 1
            logger.info(
                "Enqueued task %s (priority=%s, queue_size=%d)",
                task.task_id, task.priority.name, len(self._heap),
            )
            return task.task_id

    def dequeue(self, device_serial: str = "", worker_id: str = "") -> Optional[Task]:
        """Get the highest-priority task from the queue.

        Args:
            device_serial: Device to assign.
            worker_id:     Worker to assign.

        Returns:
            Task or None if queue is empty.
        """
        with self._lock:
            skipped: set[str] = set()
            while self._heap:
                _, _, task_id = heapq.heappop(self._heap)
                task = self._tasks.get(task_id)

                if task is None:
                    continue

                if not task.is_runnable:
                    continue

                # Check dependencies
                if task.depends_on:
                    all_done = all(
                        self._tasks.get(dep_id, Task()).status == TaskStatus.COMPLETED
                        for dep_id in task.depends_on
                    )
                    if not all_done:
                        if task_id in skipped:
                            # Already skipped this task once — stop to avoid infinite loop
                            heapq.heappush(
                                self._heap,
                                (task.priority.value, time.time(), task_id),
                            )
                            break
                        skipped.add(task_id)
                        # Re-enqueue with slight delay
                        heapq.heappush(
                            self._heap,
                            (task.priority.value, time.time(), task_id),
                        )
                        continue

                task.mark_assigned(device_serial, worker_id)
                logger.info(
                    "Dequeued task %s → device=%s worker=%s",
                    task_id, device_serial, worker_id,
                )
                return task

        return None

    def peek(self) -> Optional[Task]:
        """Look at the highest-priority task without removing it."""
        with self._lock:
            for _, _, task_id in self._heap:
                task = self._tasks.get(task_id)
                if task and task.is_runnable:
                    return task
        return None

    def complete(self, task_id: str) -> None:
        """Mark a task as completed."""
        with self._lock:
            task = self._tasks.get(task_id)
            if task is None:
                raise TaskNotFoundError(task_id)
            task.mark_completed()
            logger.info("Task completed: %s (%.1fs)", task_id, task.duration)

    def fail(self, task_id: str, error: str = "") -> None:
        """Mark a task as failed (with optional retry)."""
        with self._lock:
            task = self._tasks.get(task_id)
            if task is None:
                raise TaskNotFoundError(task_id)

            if task.can_retry():
                task.mark_retrying()
                heapq.heappush(
                    self._heap,
                    (task.priority.value, time.time(), task_id),
                )
                logger.warning(
                    "Task %s failed, retrying (%d/%d): %s",
                    task_id, task.retry_count, task.max_retries, error,
                )
            else:
                task.mark_failed(error)
                logger.error("Task %s permanently failed: %s", task_id, error)

    def cancel(self, task_id: str) -> None:
        """Cancel a task."""
        with self._lock:
            task = self._tasks.get(task_id)
            if task is None:
                raise TaskNotFoundError(task_id)
            task.mark_cancelled()
            logger.info("Task cancelled: %s", task_id)

    def delete(self, task_id: str) -> None:
        """Delete a task from queue storage.

        Note:
            Running tasks cannot be deleted directly.
        """
        with self._lock:
            task = self._tasks.get(task_id)
            if task is None:
                raise TaskNotFoundError(task_id)

            if task.status in (TaskStatus.ASSIGNED, TaskStatus.RUNNING):
                raise TaskQueueError(f"Cannot delete running task: {task_id}")

            del self._tasks[task_id]
            logger.info("Task deleted: %s", task_id)

    def get(self, task_id: str) -> Optional[Task]:
        """Get a task by ID."""
        return self._tasks.get(task_id)

    def get_status(self, task_id: str) -> Optional[TaskStatus]:
        """Get task status."""
        task = self._tasks.get(task_id)
        return task.status if task else None

    # ── Batch operations ───────────────────────────────────────

    def enqueue_batch(self, tasks: list[Task]) -> list[str]:
        """Enqueue multiple tasks."""
        return [self.enqueue(t) for t in tasks]

    def list_pending(self) -> list[Task]:
        """Return all pending/queued tasks."""
        return [
            t for t in self._tasks.values()
            if t.is_runnable
        ]

    def list_running(self) -> list[Task]:
        """Return all running tasks."""
        return [
            t for t in self._tasks.values()
            if t.status in (TaskStatus.ASSIGNED, TaskStatus.RUNNING)
        ]

    def list_completed(self) -> list[Task]:
        """Return all completed tasks."""
        return [
            t for t in self._tasks.values()
            if t.status == TaskStatus.COMPLETED
        ]

    def list_failed(self) -> list[Task]:
        """Return all failed tasks."""
        return [
            t for t in self._tasks.values()
            if t.status == TaskStatus.FAILED
        ]

    def list_all(self) -> list[Task]:
        """Return all tasks."""
        return list(self._tasks.values())

    # ── Stats ──────────────────────────────────────────────────

    @property
    def size(self) -> int:
        """Number of runnable tasks in queue."""
        return sum(1 for t in self._tasks.values() if t.is_runnable)

    @property
    def total(self) -> int:
        """Total number of tasks (all states)."""
        return len(self._tasks)

    def stats(self) -> dict:
        """Get queue statistics."""
        statuses = {}
        for task in self._tasks.values():
            status = task.status.value
            statuses[status] = statuses.get(status, 0) + 1

        return {
            "total": self.total,
            "queue_size": self.size,
            "by_status": statuses,
            "total_enqueued": self._counter,
        }

    # ── Timeout detection ──────────────────────────────────────

    def check_timeouts(self) -> list[str]:
        """Check for timed-out tasks and mark them.

        Returns:
            List of timed-out task IDs.
        """
        timed_out = []
        with self._lock:
            for task in self._tasks.values():
                if task.status == TaskStatus.RUNNING and task.is_timed_out:
                    task.mark_timeout()
                    timed_out.append(task.task_id)
                    logger.warning("Task timed out: %s", task.task_id)

        return timed_out

    # ── Cleanup ────────────────────────────────────────────────

    def clear(self) -> None:
        """Clear all tasks."""
        with self._lock:
            self._tasks.clear()
            self._heap.clear()
            logger.info("Queue cleared")

    def purge_completed(self, older_than: float = 3600) -> int:
        """Remove completed tasks older than N seconds.

        Args:
            older_than: Age threshold in seconds.

        Returns:
            Number of purged tasks.
        """
        cutoff = time.time() - older_than
        to_remove = []
        with self._lock:
            for tid, task in self._tasks.items():
                if task.is_terminal and task.completed_at < cutoff:
                    to_remove.append(tid)
            for tid in to_remove:
                del self._tasks[tid]

        if to_remove:
            logger.info("Purged %d completed tasks", len(to_remove))
        return len(to_remove)

    def __len__(self) -> int:
        return self.size

    def __repr__(self) -> str:
        return f"InMemoryTaskQueue(size={self.size}, total={self.total})"
