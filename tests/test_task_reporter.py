"""
Tests for src.worker.task_reporter — TaskReporter.
"""

import json
import time
import pytest
from pathlib import Path
from src.queue.task_models import Task, TaskPriority, TaskStatus
from src.worker.task_reporter import TaskReporter, TaskReport


def _make_completed_task(name="TestTask", device="DEV-001", worker="WRK-001"):
    """Helper to create a completed task with timing."""
    t = Task(name=name, priority=TaskPriority.NORMAL)
    t.mark_assigned(device, worker)
    t.mark_running()
    time.sleep(0.01)
    t.mark_completed()
    return t


def _make_failed_task(name="FailTask", error="Something broke"):
    t = Task(name=name, max_retries=0)
    t.mark_assigned("DEV-F", "WRK-F")
    t.mark_running()
    t.mark_failed(error)
    return t


class TestRecord:
    """Recording task results."""

    def test_record_creates_report(self, tmp_reports_dir):
        reporter = TaskReporter(tmp_reports_dir)
        task = _make_completed_task()
        report = reporter.record(task, steps_passed=5, total_steps=5)

        assert isinstance(report, TaskReport)
        assert report.task_id == task.task_id
        assert report.task_name == "TestTask"
        assert report.status == "completed"
        assert report.steps_passed == 5
        assert report.total_steps == 5
        assert report.duration > 0

    def test_record_failed_task(self, tmp_reports_dir):
        reporter = TaskReporter(tmp_reports_dir)
        task = _make_failed_task()
        report = reporter.record(task)
        assert report.status == "failed"
        assert report.error == "Something broke"

    def test_count_increments(self, tmp_reports_dir):
        reporter = TaskReporter(tmp_reports_dir)
        assert reporter.count == 0
        reporter.record(_make_completed_task())
        assert reporter.count == 1
        reporter.record(_make_completed_task("T2"))
        assert reporter.count == 2


class TestSummary:
    """Summary statistics."""

    def test_summary_empty(self, tmp_reports_dir):
        reporter = TaskReporter(tmp_reports_dir)
        s = reporter.summary()
        assert s["total_tasks"] == 0
        assert s["success_rate"] == "N/A"

    def test_summary_with_data(self, tmp_reports_dir):
        reporter = TaskReporter(tmp_reports_dir)
        reporter.record(_make_completed_task("T1"))
        reporter.record(_make_completed_task("T2"))
        reporter.record(_make_failed_task("T3"))

        s = reporter.summary()
        assert s["total_tasks"] == 3
        assert s["completed"] == 2
        assert s["failed"] == 1
        assert "66" in s["success_rate"]  # 66.7%

    def test_summary_device_stats(self, tmp_reports_dir):
        reporter = TaskReporter(tmp_reports_dir)
        reporter.record(_make_completed_task("T1", device="DEV-A"))
        reporter.record(_make_completed_task("T2", device="DEV-B"))

        s = reporter.summary()
        assert "DEV-A" in s["device_stats"]
        assert "DEV-B" in s["device_stats"]
        assert s["device_stats"]["DEV-A"]["completed"] == 1


class TestSaveReport:
    """Saving reports to disk."""

    def test_save_creates_file(self, tmp_reports_dir):
        reporter = TaskReporter(tmp_reports_dir)
        reporter.record(_make_completed_task())
        filepath = reporter.save_report("test_output.json")

        assert Path(filepath).exists()
        with open(filepath) as f:
            data = json.load(f)
        assert "summary" in data
        assert "reports" in data
        assert len(data["reports"]) == 1

    def test_save_auto_filename(self, tmp_reports_dir):
        reporter = TaskReporter(tmp_reports_dir)
        reporter.record(_make_completed_task())
        filepath = reporter.save_report()
        assert Path(filepath).exists()
        assert "report_" in filepath

    def test_save_report_content(self, tmp_reports_dir):
        reporter = TaskReporter(tmp_reports_dir)
        reporter.record(_make_completed_task("SaveTest"), steps_passed=3, total_steps=5)
        filepath = reporter.save_report("content_test.json")

        with open(filepath) as f:
            data = json.load(f)
        report = data["reports"][0]
        assert report["task_name"] == "SaveTest"
        assert report["steps_passed"] == 3
        assert report["total_steps"] == 5


class TestGetReports:
    """Filtered report retrieval."""

    def test_get_all_reports(self, tmp_reports_dir):
        reporter = TaskReporter(tmp_reports_dir)
        reporter.record(_make_completed_task())
        reporter.record(_make_failed_task())
        all_reports = reporter.get_reports()
        assert len(all_reports) == 2

    def test_get_reports_filtered(self, tmp_reports_dir):
        reporter = TaskReporter(tmp_reports_dir)
        reporter.record(_make_completed_task())
        reporter.record(_make_failed_task())

        completed = reporter.get_reports(status="completed")
        assert len(completed) == 1
        assert completed[0].status == "completed"

        failed = reporter.get_reports(status="failed")
        assert len(failed) == 1


class TestClear:
    """Clear all reports."""

    def test_clear(self, tmp_reports_dir):
        reporter = TaskReporter(tmp_reports_dir)
        reporter.record(_make_completed_task())
        reporter.record(_make_completed_task())
        assert reporter.count == 2
        reporter.clear()
        assert reporter.count == 0


class TestRepr:
    def test_repr(self, tmp_reports_dir):
        reporter = TaskReporter(tmp_reports_dir)
        assert "TaskReporter" in repr(reporter)
