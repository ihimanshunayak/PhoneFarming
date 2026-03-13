"""
Tests for src.queue.task_models — Task, TaskPriority, TaskStatus.
"""

import time
import pytest
from src.queue.task_models import Task, TaskPriority, TaskStatus


class TestTaskPriority:
    """Priority enum ordering."""

    def test_priority_ordering(self):
        assert TaskPriority.CRITICAL < TaskPriority.HIGH < TaskPriority.NORMAL
        assert TaskPriority.NORMAL < TaskPriority.LOW < TaskPriority.BACKGROUND

    def test_priority_values(self):
        assert TaskPriority.CRITICAL == 0
        assert TaskPriority.BACKGROUND == 4

    def test_all_five_levels(self):
        assert len(TaskPriority) == 5


class TestTaskStatus:
    """Status enum."""

    def test_nine_statuses(self):
        assert len(TaskStatus) == 9

    def test_status_values(self):
        assert TaskStatus.PENDING.value == "pending"
        assert TaskStatus.COMPLETED.value == "completed"
        assert TaskStatus.FAILED.value == "failed"
        assert TaskStatus.TIMEOUT.value == "timeout"


class TestTaskDefaults:
    """Task creation with defaults."""

    def test_auto_id(self):
        t = Task()
        assert t.task_id.startswith("TSK-")
        assert len(t.task_id) == 12  # "TSK-" + 8 hex chars

    def test_default_status_pending(self):
        t = Task()
        assert t.status == TaskStatus.PENDING

    def test_default_priority_normal(self):
        t = Task()
        assert t.priority == TaskPriority.NORMAL

    def test_default_timeout(self):
        t = Task()
        assert t.timeout == 300.0

    def test_default_retries(self):
        t = Task()
        assert t.max_retries == 2
        assert t.retry_count == 0

    def test_unique_ids(self):
        ids = {Task().task_id for _ in range(50)}
        assert len(ids) == 50


class TestTaskLifecycle:
    """State transition methods."""

    def test_mark_queued(self, sample_task):
        sample_task.mark_queued()
        assert sample_task.status == TaskStatus.QUEUED

    def test_mark_assigned(self, sample_task):
        sample_task.mark_assigned("DEVICE-001", "WORKER-001")
        assert sample_task.status == TaskStatus.ASSIGNED
        assert sample_task.assigned_device == "DEVICE-001"
        assert sample_task.assigned_worker == "WORKER-001"

    def test_mark_running_sets_started_at(self, sample_task):
        before = time.time()
        sample_task.mark_running()
        after = time.time()

        assert sample_task.status == TaskStatus.RUNNING
        assert before <= sample_task.started_at <= after

    def test_mark_completed(self, sample_task):
        sample_task.mark_running()
        sample_task.mark_completed()
        assert sample_task.status == TaskStatus.COMPLETED
        assert sample_task.completed_at > 0

    def test_mark_failed(self, sample_task):
        sample_task.mark_failed("Something broke")
        assert sample_task.status == TaskStatus.FAILED
        assert sample_task.last_error == "Something broke"
        assert sample_task.completed_at > 0

    def test_mark_retrying(self, sample_task):
        sample_task.mark_retrying()
        assert sample_task.status == TaskStatus.RETRYING
        assert sample_task.retry_count == 1

    def test_mark_cancelled(self, sample_task):
        sample_task.mark_cancelled()
        assert sample_task.status == TaskStatus.CANCELLED
        assert sample_task.completed_at > 0

    def test_mark_timeout(self, sample_task):
        sample_task.mark_timeout()
        assert sample_task.status == TaskStatus.TIMEOUT
        assert "timed out" in sample_task.last_error.lower()


class TestTaskProperties:
    """Computed properties."""

    def test_is_terminal_completed(self, sample_task):
        sample_task.mark_completed()
        assert sample_task.is_terminal is True

    def test_is_terminal_failed(self, sample_task):
        sample_task.mark_failed()
        assert sample_task.is_terminal is True

    def test_is_terminal_cancelled(self, sample_task):
        sample_task.mark_cancelled()
        assert sample_task.is_terminal is True

    def test_is_terminal_timeout(self, sample_task):
        sample_task.mark_timeout()
        assert sample_task.is_terminal is True

    def test_not_terminal_pending(self, sample_task):
        assert sample_task.is_terminal is False

    def test_is_runnable_pending(self, sample_task):
        assert sample_task.is_runnable is True

    def test_is_runnable_queued(self, sample_task):
        sample_task.mark_queued()
        assert sample_task.is_runnable is True

    def test_is_runnable_retrying(self, sample_task):
        sample_task.mark_retrying()
        assert sample_task.is_runnable is True

    def test_not_runnable_running(self, sample_task):
        sample_task.mark_running()
        assert sample_task.is_runnable is False

    def test_duration_zero_when_not_started(self, sample_task):
        assert sample_task.duration == 0

    def test_duration_positive_when_running(self, sample_task):
        sample_task.mark_running()
        time.sleep(0.01)
        assert sample_task.duration > 0

    def test_can_retry(self, sample_task):
        assert sample_task.can_retry() is True
        sample_task.retry_count = 2
        assert sample_task.can_retry() is False

    def test_is_timed_out_false_when_not_started(self, sample_task):
        assert sample_task.is_timed_out is False

    def test_is_timed_out_with_zero_timeout(self, sample_task):
        sample_task.timeout = 0
        sample_task.mark_running()
        assert sample_task.is_timed_out is False  # timeout <= 0 disabled


class TestTaskSerialization:
    """to_dict / from_dict round-trip."""

    def test_to_dict(self, sample_task):
        d = sample_task.to_dict()
        assert d["task_id"] == "TSK-test0001"
        assert d["name"] == "Test Login"
        assert d["priority"] == TaskPriority.NORMAL.value
        assert d["status"] == TaskStatus.PENDING.value
        assert d["tags"] == ["test", "login"]

    def test_from_dict(self):
        data = {
            "task_id": "TSK-abcdef01",
            "name": "Restored Task",
            "priority": 1,
            "status": "running",
            "timeout": 120.0,
            "max_retries": 5,
        }
        t = Task.from_dict(data)
        assert t.task_id == "TSK-abcdef01"
        assert t.name == "Restored Task"
        assert t.priority == TaskPriority.HIGH
        assert t.status == TaskStatus.RUNNING
        assert t.timeout == 120.0
        assert t.max_retries == 5

    def test_round_trip(self, sample_task):
        d = sample_task.to_dict()
        restored = Task.from_dict(d)
        assert restored.task_id == sample_task.task_id
        assert restored.name == sample_task.name
        assert restored.priority == sample_task.priority
        assert restored.status == sample_task.status
        assert restored.tags == sample_task.tags

    def test_from_dict_defaults(self):
        """Partial dict should fill defaults."""
        t = Task.from_dict({"name": "Minimal"})
        assert t.name == "Minimal"
        assert t.priority == TaskPriority.NORMAL
        assert t.max_retries == 2
