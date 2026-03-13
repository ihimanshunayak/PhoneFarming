"""
Tests for src.queue.task_queue — InMemoryTaskQueue.
"""

import time
import pytest
from src.queue.task_models import Task, TaskPriority, TaskStatus
from src.queue.task_queue import InMemoryTaskQueue
from src.core.exceptions import TaskNotFoundError


class TestEnqueue:
    """Enqueue operations."""

    def test_enqueue_returns_task_id(self, task_queue, sample_task):
        tid = task_queue.enqueue(sample_task)
        assert tid == sample_task.task_id

    def test_enqueue_marks_queued(self, task_queue, sample_task):
        task_queue.enqueue(sample_task)
        assert sample_task.status == TaskStatus.QUEUED

    def test_enqueue_increments_size(self, task_queue):
        assert task_queue.size == 0
        task_queue.enqueue(Task(name="T1"))
        assert task_queue.size == 1
        task_queue.enqueue(Task(name="T2"))
        assert task_queue.size == 2

    def test_total_matches_enqueue_count(self, task_queue):
        for i in range(5):
            task_queue.enqueue(Task(name=f"T{i}"))
        assert task_queue.total == 5


class TestDequeue:
    """Dequeue with priority ordering."""

    def test_dequeue_empty_returns_none(self, task_queue):
        assert task_queue.dequeue() is None

    def test_dequeue_returns_task(self, task_queue, sample_task):
        task_queue.enqueue(sample_task)
        result = task_queue.dequeue("DEV-001", "WRK-001")
        assert result is not None
        assert result.task_id == sample_task.task_id

    def test_dequeue_marks_assigned(self, task_queue, sample_task):
        task_queue.enqueue(sample_task)
        result = task_queue.dequeue("DEV-001", "WRK-001")
        assert result.status == TaskStatus.ASSIGNED
        assert result.assigned_device == "DEV-001"
        assert result.assigned_worker == "WRK-001"

    def test_priority_ordering(self, task_queue):
        low = Task(name="Low", priority=TaskPriority.LOW)
        high = Task(name="High", priority=TaskPriority.HIGH)
        critical = Task(name="Critical", priority=TaskPriority.CRITICAL)

        # Enqueue in reverse order
        task_queue.enqueue(low)
        task_queue.enqueue(high)
        task_queue.enqueue(critical)

        # Dequeue should be priority-ordered
        assert task_queue.dequeue().name == "Critical"
        assert task_queue.dequeue().name == "High"
        assert task_queue.dequeue().name == "Low"

    def test_fifo_within_same_priority(self, task_queue):
        t1 = Task(name="First", priority=TaskPriority.NORMAL)
        t2 = Task(name="Second", priority=TaskPriority.NORMAL)
        # Small delay to ensure different created_at
        time.sleep(0.01)
        t2.created_at = time.time()

        task_queue.enqueue(t1)
        task_queue.enqueue(t2)

        result = task_queue.dequeue()
        assert result.name == "First"


class TestPeek:
    """Peek without dequeue."""

    def test_peek_empty(self, task_queue):
        assert task_queue.peek() is None

    def test_peek_returns_highest_priority(self, task_queue):
        task_queue.enqueue(Task(name="Low", priority=TaskPriority.LOW))
        task_queue.enqueue(Task(name="High", priority=TaskPriority.HIGH))

        peeked = task_queue.peek()
        assert peeked.name == "High"
        # Peek should not remove task
        assert task_queue.size == 2


class TestComplete:
    """Complete operations."""

    def test_complete_marks_task(self, task_queue, sample_task):
        task_queue.enqueue(sample_task)
        task_queue.dequeue()
        task_queue.complete(sample_task.task_id)
        assert sample_task.status == TaskStatus.COMPLETED

    def test_complete_unknown_raises(self, task_queue):
        with pytest.raises(TaskNotFoundError):
            task_queue.complete("TSK-nonexistent")


class TestFail:
    """Fail with retry logic."""

    def test_fail_with_retry(self, task_queue, sample_task):
        task_queue.enqueue(sample_task)
        task_queue.dequeue()
        task_queue.fail(sample_task.task_id, "first error")

        # Should be retrying, not failed
        assert sample_task.status == TaskStatus.RETRYING
        assert sample_task.retry_count == 1

    def test_fail_exhausts_retries(self, task_queue, sample_task):
        sample_task.max_retries = 1
        task_queue.enqueue(sample_task)
        task_queue.dequeue()

        task_queue.fail(sample_task.task_id, "error1")
        assert sample_task.status == TaskStatus.RETRYING

        # Dequeue again (now retrying task is re-enqueued)
        task_queue.dequeue()
        task_queue.fail(sample_task.task_id, "error2")
        assert sample_task.status == TaskStatus.FAILED

    def test_fail_unknown_raises(self, task_queue):
        with pytest.raises(TaskNotFoundError):
            task_queue.fail("TSK-nonexistent", "oops")


class TestCancel:
    """Cancel operations."""

    def test_cancel_task(self, task_queue, sample_task):
        task_queue.enqueue(sample_task)
        task_queue.cancel(sample_task.task_id)
        assert sample_task.status == TaskStatus.CANCELLED

    def test_cancel_unknown_raises(self, task_queue):
        with pytest.raises(TaskNotFoundError):
            task_queue.cancel("TSK-nonexistent")


class TestGet:
    """Direct task access."""

    def test_get_existing(self, task_queue, sample_task):
        task_queue.enqueue(sample_task)
        assert task_queue.get(sample_task.task_id) is sample_task

    def test_get_unknown_returns_none(self, task_queue):
        assert task_queue.get("TSK-nonexistent") is None

    def test_get_status(self, task_queue, sample_task):
        task_queue.enqueue(sample_task)
        assert task_queue.get_status(sample_task.task_id) == TaskStatus.QUEUED

    def test_get_status_unknown(self, task_queue):
        assert task_queue.get_status("TSK-nope") is None


class TestBatchAndListing:
    """Batch enqueue, list queries."""

    def test_enqueue_batch(self, task_queue):
        tasks = [Task(name=f"T{i}") for i in range(5)]
        ids = task_queue.enqueue_batch(tasks)
        assert len(ids) == 5
        assert task_queue.total == 5

    def test_list_pending(self, task_queue):
        task_queue.enqueue(Task(name="A"))
        task_queue.enqueue(Task(name="B"))
        task_queue.dequeue()  # assigns one
        pending = task_queue.list_pending()
        assert len(pending) == 1

    def test_list_running(self, task_queue):
        t = Task(name="R")
        task_queue.enqueue(t)
        task_queue.dequeue()
        running = task_queue.list_running()
        assert len(running) == 1

    def test_list_completed(self, task_queue):
        t = Task(name="C")
        task_queue.enqueue(t)
        task_queue.dequeue()
        task_queue.complete(t.task_id)
        assert len(task_queue.list_completed()) == 1

    def test_list_failed(self, task_queue):
        t = Task(name="F", max_retries=0)
        task_queue.enqueue(t)
        task_queue.dequeue()
        task_queue.fail(t.task_id, "err")
        assert len(task_queue.list_failed()) == 1

    def test_list_all(self, task_queue):
        for i in range(3):
            task_queue.enqueue(Task(name=f"T{i}"))
        assert len(task_queue.list_all()) == 3


class TestStats:
    """Queue statistics."""

    def test_stats_structure(self, task_queue):
        s = task_queue.stats()
        assert "total" in s
        assert "queue_size" in s
        assert "by_status" in s
        assert "total_enqueued" in s

    def test_stats_counts(self, task_queue):
        task_queue.enqueue(Task(name="A"))
        task_queue.enqueue(Task(name="B"))
        task_queue.dequeue()
        s = task_queue.stats()
        assert s["total"] == 2
        assert s["total_enqueued"] == 2


class TestTimeouts:
    """Timeout detection."""

    def test_check_timeouts_marks_timed_out(self, task_queue):
        t = Task(name="Slow", timeout=0.01)
        task_queue.enqueue(t)
        task_queue.dequeue()
        t.mark_running()
        time.sleep(0.02)

        timed_out = task_queue.check_timeouts()
        assert t.task_id in timed_out
        assert t.status == TaskStatus.TIMEOUT

    def test_check_timeouts_no_false_positives(self, task_queue):
        t = Task(name="Fast", timeout=999)
        task_queue.enqueue(t)
        task_queue.dequeue()
        t.mark_running()
        assert task_queue.check_timeouts() == []


class TestCleanup:
    """Clear and purge."""

    def test_clear(self, task_queue):
        for i in range(5):
            task_queue.enqueue(Task(name=f"T{i}"))
        task_queue.clear()
        assert task_queue.total == 0
        assert task_queue.size == 0

    def test_purge_completed(self, task_queue):
        t = Task(name="Old")
        task_queue.enqueue(t)
        task_queue.dequeue()
        task_queue.complete(t.task_id)
        # Make it look old
        t.completed_at = time.time() - 7200
        purged = task_queue.purge_completed(older_than=3600)
        assert purged == 1

    def test_len(self, task_queue):
        assert len(task_queue) == 0
        task_queue.enqueue(Task(name="X"))
        assert len(task_queue) == 1

    def test_repr(self, task_queue):
        assert "InMemoryTaskQueue" in repr(task_queue)


class TestDependencies:
    """Dependency-based dequeue."""

    def test_blocks_on_unfinished_dependency(self, task_queue):
        dep = Task(task_id="TSK-dep00001", name="Dependency")
        child = Task(task_id="TSK-child001", name="Child", depends_on=["TSK-dep00001"])

        task_queue.enqueue(dep)
        task_queue.enqueue(child)

        # Dequeue gives dep first (no deps, same priority)
        first = task_queue.dequeue()
        assert first.task_id == "TSK-dep00001"

        # Child cannot be dequeued yet (dependency not completed)
        second = task_queue.dequeue()
        assert second is None

    def test_unblocks_after_dependency_completed(self, task_queue):
        dep = Task(task_id="TSK-dep00002", name="Dep")
        child = Task(task_id="TSK-child002", name="Child", depends_on=["TSK-dep00002"])

        task_queue.enqueue(dep)
        task_queue.enqueue(child)

        task_queue.dequeue()
        task_queue.complete("TSK-dep00002")

        # Now child should be dequeueble
        result = task_queue.dequeue()
        assert result is not None
        assert result.task_id == "TSK-child002"
