"""
Tests for src.monitoring.metrics — MetricsCollector.
"""

import pytest
from src.monitoring.metrics import MetricsCollector, Metric, get_metrics


class TestMetricDataclass:
    """Metric data point."""

    def test_metric_creation(self):
        m = Metric(name="test", value=42.0)
        assert m.name == "test"
        assert m.value == 42.0
        assert m.timestamp > 0
        assert m.tags == {}


class TestCounters:
    """Counter operations."""

    def test_increment(self, metrics_collector):
        metrics_collector.increment("tasks.done")
        assert metrics_collector.get_counter("tasks.done") == 1.0

    def test_increment_by_value(self, metrics_collector):
        metrics_collector.increment("tasks.done", 5)
        assert metrics_collector.get_counter("tasks.done") == 5.0

    def test_increment_accumulates(self, metrics_collector):
        metrics_collector.increment("x")
        metrics_collector.increment("x")
        metrics_collector.increment("x", 3)
        assert metrics_collector.get_counter("x") == 5.0

    def test_decrement(self, metrics_collector):
        metrics_collector.increment("y", 10)
        metrics_collector.decrement("y", 3)
        assert metrics_collector.get_counter("y") == 7.0

    def test_get_counter_unknown(self, metrics_collector):
        assert metrics_collector.get_counter("nope") == 0.0


class TestGauges:
    """Gauge operations."""

    def test_gauge_set(self, metrics_collector):
        metrics_collector.gauge("cpu", 55.2)
        assert metrics_collector.get_gauge("cpu") == 55.2

    def test_gauge_overwrite(self, metrics_collector):
        metrics_collector.gauge("cpu", 50)
        metrics_collector.gauge("cpu", 80)
        assert metrics_collector.get_gauge("cpu") == 80

    def test_get_gauge_unknown(self, metrics_collector):
        assert metrics_collector.get_gauge("nope") == 0.0


class TestTimings:
    """Timing operations."""

    def test_timing_record(self, metrics_collector):
        metrics_collector.timing("task.dur", 1.5)
        metrics_collector.timing("task.dur", 2.0)
        metrics_collector.timing("task.dur", 3.0)

        stats = metrics_collector.get_timing_stats("task.dur")
        assert stats["count"] == 3
        assert stats["min"] == 1.5
        assert stats["max"] == 3.0
        assert stats["avg"] == pytest.approx(2.167, abs=0.01)

    def test_timing_stats_empty(self, metrics_collector):
        stats = metrics_collector.get_timing_stats("nope")
        assert stats["count"] == 0
        assert stats["min"] == 0

    def test_timing_p95(self, metrics_collector):
        for i in range(100):
            metrics_collector.timing("latency", float(i))
        stats = metrics_collector.get_timing_stats("latency")
        assert stats["p95"] >= 90  # 95th percentile of 0..99

    def test_timing_truncation(self, metrics_collector):
        """Timings are capped at 100 entries per name."""
        for i in range(150):
            metrics_collector.timing("big", float(i))
        stats = metrics_collector.get_timing_stats("big")
        assert stats["count"] == 100


class TestSummary:
    """Full summary output."""

    def test_summary_structure(self, metrics_collector):
        metrics_collector.increment("a")
        metrics_collector.gauge("b", 10)
        metrics_collector.timing("c", 1.0)

        summary = metrics_collector.get_summary()
        assert "uptime" in summary
        assert "counters" in summary
        assert "gauges" in summary
        assert "timings" in summary
        assert "total_metrics_recorded" in summary
        assert summary["counters"]["a"] == 1.0
        assert summary["gauges"]["b"] == 10

    def test_uptime_positive(self, metrics_collector):
        summary = metrics_collector.get_summary()
        assert summary["uptime"] >= 0


class TestSystemMetrics:
    """System metrics (psutil-dependent)."""

    def test_returns_dict(self, metrics_collector):
        result = metrics_collector.get_system_metrics()
        assert isinstance(result, dict)
        # Should have at least one key regardless of psutil
        assert len(result) > 0


class TestReset:
    """Reset clears everything."""

    def test_reset(self, metrics_collector):
        metrics_collector.increment("x")
        metrics_collector.gauge("y", 5)
        metrics_collector.timing("z", 1.0)
        metrics_collector.reset()

        assert metrics_collector.get_counter("x") == 0.0
        assert metrics_collector.get_gauge("y") == 0.0
        assert metrics_collector.get_timing_stats("z")["count"] == 0


class TestHistoryLimit:
    """History is capped at max_history."""

    def test_history_capped(self):
        mc = MetricsCollector(max_history=10)
        for i in range(20):
            mc.increment("counter")
        summary = mc.get_summary()
        assert summary["total_metrics_recorded"] == 10


class TestGlobalSingleton:
    """get_metrics() returns a singleton."""

    def test_singleton(self):
        m1 = get_metrics()
        m2 = get_metrics()
        assert m1 is m2
