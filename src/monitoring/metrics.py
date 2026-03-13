"""
PhoneFarming - Metrics Collector (T073-T074)

Collects runtime metrics: device stats, task throughput, system resources.
"""

from __future__ import annotations

import logging
import os
import time
import threading
from collections import defaultdict
from dataclasses import dataclass, field
from typing import Optional

logger = logging.getLogger(__name__)


@dataclass
class Metric:
    """A single metric data point."""
    name: str
    value: float
    timestamp: float = field(default_factory=time.time)
    tags: dict = field(default_factory=dict)


class MetricsCollector:
    """
    In-memory metrics collection for monitoring.

    Usage:
        metrics = MetricsCollector()
        metrics.increment("tasks.completed")
        metrics.gauge("devices.online", 5)
        metrics.timing("task.duration", 12.5, tags={"task": "login"})
        summary = metrics.get_summary()
    """

    def __init__(self, max_history: int = 1000):
        self._counters: dict[str, float] = defaultdict(float)
        self._gauges: dict[str, float] = {}
        self._timings: dict[str, list[float]] = defaultdict(list)
        self._history: list[Metric] = []
        self._max_history = max_history
        self._lock = threading.Lock()
        self._start_time = time.time()

    # ── Counter ────────────────────────────────────────────────

    def increment(self, name: str, value: float = 1.0, tags: Optional[dict] = None) -> None:
        """Increment a counter metric."""
        with self._lock:
            self._counters[name] += value
            self._record(name, self._counters[name], tags)

    def decrement(self, name: str, value: float = 1.0) -> None:
        """Decrement a counter metric."""
        with self._lock:
            self._counters[name] -= value

    # ── Gauge ──────────────────────────────────────────────────

    def gauge(self, name: str, value: float, tags: Optional[dict] = None) -> None:
        """Set an absolute gauge value."""
        with self._lock:
            self._gauges[name] = value
            self._record(name, value, tags)

    # ── Timing ─────────────────────────────────────────────────

    def timing(self, name: str, duration: float, tags: Optional[dict] = None) -> None:
        """Record a timing measurement."""
        with self._lock:
            self._timings[name].append(duration)
            # Keep last 100 per timing
            if len(self._timings[name]) > 100:
                self._timings[name] = self._timings[name][-100:]
            self._record(name, duration, tags)

    # ── Internal ───────────────────────────────────────────────

    def _record(self, name: str, value: float, tags: Optional[dict] = None) -> None:
        metric = Metric(name=name, value=value, tags=tags or {})
        self._history.append(metric)
        if len(self._history) > self._max_history:
            self._history = self._history[-self._max_history:]

    # ── Retrieval ──────────────────────────────────────────────

    def get_counter(self, name: str) -> float:
        return self._counters.get(name, 0.0)

    def get_gauge(self, name: str) -> float:
        return self._gauges.get(name, 0.0)

    def get_timing_stats(self, name: str) -> dict:
        """Get statistical summary for a timing metric."""
        values = self._timings.get(name, [])
        if not values:
            return {"count": 0, "min": 0, "max": 0, "avg": 0, "p95": 0}

        sorted_vals = sorted(values)
        count = len(sorted_vals)
        p95_idx = int(count * 0.95)

        return {
            "count": count,
            "min": round(sorted_vals[0], 3),
            "max": round(sorted_vals[-1], 3),
            "avg": round(sum(sorted_vals) / count, 3),
            "p95": round(sorted_vals[min(p95_idx, count - 1)], 3),
        }

    def get_summary(self) -> dict:
        """Get full metrics summary."""
        with self._lock:
            timing_stats = {}
            for name in self._timings:
                timing_stats[name] = self.get_timing_stats(name)

            return {
                "uptime": round(time.time() - self._start_time, 1),
                "counters": dict(self._counters),
                "gauges": dict(self._gauges),
                "timings": timing_stats,
                "total_metrics_recorded": len(self._history),
            }

    def get_system_metrics(self) -> dict:
        """Get basic system resource metrics."""
        try:
            import psutil
            return {
                "cpu_percent": psutil.cpu_percent(interval=0.1),
                "memory_percent": psutil.virtual_memory().percent,
                "memory_used_mb": round(psutil.virtual_memory().used / 1024 / 1024),
                "disk_percent": psutil.disk_usage("/").percent,
            }
        except ImportError:
            # psutil not installed — return basic info
            return {
                "pid": os.getpid(),
                "uptime": round(time.time() - self._start_time, 1),
            }

    def reset(self) -> None:
        """Reset all metrics."""
        with self._lock:
            self._counters.clear()
            self._gauges.clear()
            self._timings.clear()
            self._history.clear()


# Global singleton
_metrics: Optional[MetricsCollector] = None


def get_metrics() -> MetricsCollector:
    """Get the global metrics collector."""
    global _metrics
    if _metrics is None:
        _metrics = MetricsCollector()
    return _metrics
