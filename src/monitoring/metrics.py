"""
PhoneFarming - Prometheus Metrics Exporter (T071)

Exposes metrics for Prometheus scraping.
Metrics include device counts, task stats, worker health, and queue length.
"""

from __future__ import annotations

import logging
import math
import time
from collections import deque
from dataclasses import dataclass, field
from typing import Any, Dict, Optional

from prometheus_client import Counter, Gauge, Histogram, Summary, generate_latest, CONTENT_TYPE_LATEST
from fastapi import FastAPI, Response
from fastapi.responses import PlainTextResponse

from src.queue.task_queue import InMemoryTaskQueue
from src.worker.worker_pool import WorkerPool

logger = logging.getLogger(__name__)


@dataclass
class Metric:
    """A single metric data point."""

    name: str
    value: float
    timestamp: float = field(default_factory=time.time)
    tags: dict[str, str] = field(default_factory=dict)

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


class MetricsCollector:
    """In-memory metrics collector used by unit tests and lightweight runtime telemetry."""

    def __init__(self, max_history: int = 1000):
        self._start_time = time.time()
        self._max_history = max_history
        self._history: deque[Metric] = deque(maxlen=max_history)
        self._counters: dict[str, float] = {}
        self._gauges: dict[str, float] = {}
        self._timings: dict[str, deque[float]] = {}

    def _record(self, name: str, value: float, tags: Optional[dict[str, str]] = None) -> None:
        self._history.append(Metric(name=name, value=float(value), tags=tags or {}))

    # Counter APIs
    def increment(self, name: str, value: float = 1.0, tags: Optional[dict[str, str]] = None) -> float:
        new_value = self._counters.get(name, 0.0) + float(value)
        self._counters[name] = new_value
        self._record(name, new_value, tags)
        return new_value

    def decrement(self, name: str, value: float = 1.0, tags: Optional[dict[str, str]] = None) -> float:
        return self.increment(name, -float(value), tags)

    def get_counter(self, name: str) -> float:
        return float(self._counters.get(name, 0.0))

    # Gauge APIs
    def gauge(self, name: str, value: float, tags: Optional[dict[str, str]] = None) -> float:
        val = float(value)
        self._gauges[name] = val
        self._record(name, val, tags)
        return val

    def get_gauge(self, name: str) -> float:
        return float(self._gauges.get(name, 0.0))

    # Timing APIs
    def timing(self, name: str, duration_seconds: float, tags: Optional[dict[str, str]] = None) -> None:
        if name not in self._timings:
            self._timings[name] = deque(maxlen=100)
        duration = float(duration_seconds)
        self._timings[name].append(duration)
        self._record(name, duration, tags)

    def get_timing_stats(self, name: str) -> dict[str, float | int]:
        samples = list(self._timings.get(name, []))
        if not samples:
            return {
                "count": 0,
                "min": 0,
                "max": 0,
                "avg": 0,
                "p50": 0,
                "p95": 0,
            }

        samples_sorted = sorted(samples)
        n = len(samples_sorted)
        p50_idx = int(math.ceil(0.50 * n)) - 1
        p95_idx = int(math.ceil(0.95 * n)) - 1
        p50_idx = max(0, min(p50_idx, n - 1))
        p95_idx = max(0, min(p95_idx, n - 1))

        return {
            "count": n,
            "min": samples_sorted[0],
            "max": samples_sorted[-1],
            "avg": sum(samples_sorted) / n,
            "p50": samples_sorted[p50_idx],
            "p95": samples_sorted[p95_idx],
        }

    def get_summary(self) -> dict[str, Any]:
        return {
            "uptime": max(0.0, time.time() - self._start_time),
            "counters": dict(self._counters),
            "gauges": dict(self._gauges),
            "timings": {name: self.get_timing_stats(name) for name in self._timings},
            "total_metrics_recorded": len(self._history),
        }

    def get_system_metrics(self) -> dict[str, Any]:
        metrics: dict[str, Any] = {
            "uptime": max(0.0, time.time() - self._start_time),
            "timestamp": time.time(),
        }
        try:
            import psutil  # type: ignore

            metrics.update(
                {
                    "cpu_percent": psutil.cpu_percent(interval=0.0),
                    "memory_percent": psutil.virtual_memory().percent,
                    "disk_percent": psutil.disk_usage("/").percent,
                }
            )
        except Exception:
            # Keep fallback minimal but always non-empty.
            metrics["process_time"] = time.process_time()
        return metrics

    def reset(self) -> None:
        self._counters.clear()
        self._gauges.clear()
        self._timings.clear()
        self._history.clear()
        self._start_time = time.time()


_metrics_singleton: Optional[MetricsCollector] = None


def get_metrics() -> MetricsCollector:
    """Return module-level MetricsCollector singleton."""
    global _metrics_singleton
    if _metrics_singleton is None:
        _metrics_singleton = MetricsCollector()
    return _metrics_singleton
