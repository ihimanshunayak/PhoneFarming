"""
PhoneFarming - Prometheus Metrics Exporter (T071)

Exposes metrics for Prometheus scraping.
Metrics include device counts, task stats, worker health, and queue length.
"""

from __future__ import annotations

import logging
import time
from typing import Dict, Optional

from prometheus_client import Counter, Gauge, Histogram, Summary, generate_latest, CONTENT_TYPE_LATEST
from fastapi import FastAPI, Response
from fastapi.responses import PlainTextResponse

from src.queue.task_queue import InMemoryTaskQueue
from src.worker.worker_pool import WorkerPool

logger = logging.getLogger(__name__)

# ── Device Metrics ────────────────────────────────────────────

device_count = Gauge(
    'phonefarming_device_total',
    'Total number of devices',
    ['status']
)

device_battery = Gauge(
    'phonefarming_device_battery',
    'Device battery level',
    ['serial']
)

device_last_seen = Gauge(
    'phonefarming_device_last_seen_seconds',
    'Seconds since device was last seen',
    ['serial']
)

# ── Task Metrics ───────────────────────────────────────────────

task_total = Counter(
    'phonefarming_tasks_total',
    'Total number of tasks',
    ['status', 'action']
)

task_duration = Histogram(
    'phonefarming_task_duration_seconds',
    'Task execution duration',
    ['action'],
    buckets=[0.1, 0.5, 1.0, 2.0, 5.0, 10.0, 30.0, 60.0]
)

task_queue_length = Gauge(
    'phonefarming_task_queue_length',
    'Number of tasks in queue',
    ['priority']
)

task_active = Gauge(
    'phonefarming_tasks_active',
    'Number of currently running tasks'
)

# ── Worker Metrics ─────────────────────────────────────────────

worker_count = Gauge(
    'phonefarming_workers_total',
    'Total number of workers'
)

worker_idle = Gauge(
    'phonefarming_workers_idle',
    'Number of idle workers'
)

worker_busy = Gauge(
    'phonefarming_workers_busy',
    'Number of busy workers'
)

worker_tasks_completed = Counter(
    'phonefarming_worker_tasks_completed_total',
    'Total tasks completed by workers',
    ['worker_id']
)

worker_tasks_failed = Counter(
    'phonefarming_worker_tasks_failed_total',
    'Total tasks failed by workers',
    ['worker_id']
)

# ── System Metrics ────────────────────────────────────────────

system_uptime = Gauge(
    'phonefarming_system_uptime_seconds',
    'System uptime in seconds'
)

api_request_count = Counter(
    'phonefarming_api_requests_total',
    'Total API requests',
    ['method', 'endpoint', 'status']
)

api_request_duration = Histogram(
    'phonefarming_api_request_duration_seconds',
    'API request duration',
    ['method', 'endpoint'],
    buckets=[0.01, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5, 5.0]
)

# ── Queue Metrics ─────────────────────────────────────────────

queue_tasks_enqueued = Counter(
    'phonefarming_queue_tasks_enqueued_total',
    'Total tasks enqueued'
)

queue_tasks_processed = Counter(
    'phonefarming_queue_tasks_processed_total',
    'Total tasks processed'
)

queue_tasks_retried = Counter(
    'phonefarming_queue_tasks_retried_total',
    'Total task retries'
)

queue_tasks_dead_lettered = Counter(
    'phonefarming_queue_dead_lettered_total',
    'Total tasks sent to dead letter queue'
)


class MetricsExporter:
    """
    Manages and updates Prometheus metrics.

    Usage:
        exporter = MetricsExporter()
        exporter.update_device_metrics(devices)
        exporter.update_task_metrics(queue)
        exporter.update_worker_metrics(worker_pool)
    """

    def __init__(self):
        self._start_time = time.time()
        self._device_statuses: Dict[str, str] = {}

    # ── Device Metrics Updates ─────────────────────────────────

    def update_device_count(self, devices: list) -> None:
        """Update device count by status."""
        status_counts = {'available': 0, 'busy': 0, 'offline': 0, 'error': 0}

        for device in devices:
            status = getattr(device, 'status', 'offline')
            if status in status_counts:
                status_counts[status] += 1

        for status, count in status_counts.items():
            device_count.labels(status=status).set(count)

    def update_device_battery(self, serial: str, battery: int) -> None:
        """Update battery level for a device."""
        device_battery.labels(serial=serial).set(battery)

    def update_device_last_seen(self, serial: str, timestamp: float) -> None:
        """Update last seen time for a device."""
        seconds_ago = time.time() - timestamp
        device_last_seen.labels(serial=serial).set(seconds_ago)

    # ── Task Metrics Updates ──────────────────────────────────

    def record_task_completed(self, action: str, duration: float) -> None:
        """Record a completed task."""
        task_total.labels(status='completed', action=action).inc()
        task_duration.labels(action=action).observe(duration)

    def record_task_failed(self, action: str) -> None:
        """Record a failed task."""
        task_total.labels(status='failed', action=action).inc()

    def record_task_cancelled(self, action: str) -> None:
        """Record a cancelled task."""
        task_total.labels(status='cancelled', action=action).inc()

    def update_queue_metrics(self, queue: InMemoryTaskQueue) -> None:
        """Update queue-related metrics."""
        stats = queue.stats()

        # Queue length by priority
        pending = queue.list_pending()
        task_queue_length.labels(priority='high').set(
            sum(1 for t in pending if t.priority.value == 0)
        )
        task_queue_length.labels(priority='medium').set(
            sum(1 for t in pending if t.priority.value == 1)
        )
        task_queue_length.labels(priority='low').set(
            sum(1 for t in pending if t.priority.value == 2)
        )

        # Active tasks
        running = queue.list_running()
        task_active.set(len(running))

    def record_task_enqueued(self) -> None:
        """Record a task being enqueued."""
        queue_tasks_enqueued.inc()

    def record_task_processed(self) -> None:
        """Record a task being processed."""
        queue_tasks_processed.inc()

    def record_task_retried(self) -> None:
        """Record a task retry."""
        queue_tasks_retried.inc()

    def record_task_dead_lettered(self) -> None:
        """Record a task sent to dead letter queue."""
        queue_tasks_dead_lettered.inc()

    # ── Worker Metrics Updates ────────────────────────────────

    def update_worker_metrics(self, pool: WorkerPool) -> None:
        """Update worker-related metrics."""
        status = pool.get_status()

        worker_count.set(status['worker_count'])
        worker_idle.set(status['idle_workers'])
        worker_busy.set(status['busy_workers'])

        for serial, worker_status in status.get('workers', {}).items():
            worker_id = worker_status.get('worker_id', serial)
            # Individual worker stats would be tracked separately

    def record_worker_task_completed(self, worker_id: str) -> None:
        """Record a task completed by a worker."""
        worker_tasks_completed.labels(worker_id=worker_id).inc()

    def record_worker_task_failed(self, worker_id: str) -> None:
        """Record a task failed by a worker."""
        worker_tasks_failed.labels(worker_id=worker_id).inc()

    # ── System Metrics Updates ────────────────────────────────

    def update_system_uptime(self) -> None:
        """Update system uptime metric."""
        uptime = time.time() - self._start_time
        system_uptime.set(uptime)

    def record_api_request(self, method: str, endpoint: str, status: int, duration: float) -> None:
        """Record an API request."""
        api_request_count.labels(method=method, endpoint=endpoint, status=str(status)).inc()
        api_request_duration.labels(method=method, endpoint=endpoint).observe(duration)

    # ── Export ────────────────────────────────────────────────

    def generate_metrics(self) -> bytes:
        """Generate Prometheus metrics output."""
        self.update_system_uptime()
        return generate_latest()


# Global metrics instance
metrics_exporter = MetricsExporter()


# ── FastAPI Endpoint ──────────────────────────────────────────

def create_metrics_routes(app: FastAPI) -> None:
    """Add metrics endpoints to FastAPI app."""

    @app.get("/metrics")
    async def metrics():
        """Prometheus metrics endpoint."""
        return PlainTextResponse(
            content=metrics_exporter.generate_metrics(),
            media_type=CONTENT_TYPE_LATEST
        )

    @app.get("/metrics/json")
    async def metrics_json():
        """JSON format metrics endpoint."""
        return {"status": "ok", "message": "JSON metrics not implemented yet"}


# ── Utility Functions ─────────────────────────────────────────

def track_task_duration(action: str):
    """Decorator to track task duration."""
    def decorator(func):
        def wrapper(*args, **kwargs):
            start = time.time()
            try:
                result = func(*args, **kwargs)
                duration = time.time() - start
                metrics_exporter.record_task_completed(action, duration)
                return result
            except Exception:
                metrics_exporter.record_task_failed(action)
                raise
        return wrapper
    return decorator


def track_api_request(method: str, endpoint: str):
    """Decorator to track API request duration."""
    def decorator(func):
        async def wrapper(*args, **kwargs):
            start = time.time()
            try:
                result = await func(*args, **kwargs)
                duration = time.time() - start
                metrics_exporter.record_api_request(method, endpoint, 200, duration)
                return result
            except Exception as e:
                duration = time.time() - start
                status = getattr(e, 'status_code', 500)
                metrics_exporter.record_api_request(method, endpoint, status, duration)
                raise
        return wrapper
    return decorator
