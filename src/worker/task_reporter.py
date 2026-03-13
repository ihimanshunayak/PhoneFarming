"""
PhoneFarming - Task Reporter (T047)

Collects and reports task execution results.
Stores history and generates summaries.
"""

from __future__ import annotations

import json
import logging
import os
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

from src.queue.task_models import Task, TaskStatus

logger = logging.getLogger(__name__)


@dataclass
class TaskReport:
    """Report for a single task execution."""
    task_id: str
    task_name: str
    device_serial: str
    worker_id: str
    status: str
    started_at: float
    completed_at: float
    duration: float
    steps_passed: int = 0
    total_steps: int = 0
    error: str = ""
    retry_count: int = 0


class TaskReporter:
    """
    Collects task execution reports and writes them to disk.

    Usage:
        reporter = TaskReporter(reports_dir="reports")
        reporter.record(task, result)
        reporter.save_report()
        summary = reporter.summary()
    """

    def __init__(self, reports_dir: str = "reports"):
        self._reports: list[TaskReport] = []
        self._reports_dir = Path(reports_dir)
        self._reports_dir.mkdir(parents=True, exist_ok=True)
        self._start_time = time.time()

    def record(
        self,
        task: Task,
        steps_passed: int = 0,
        total_steps: int = 0,
    ) -> TaskReport:
        """Record a task execution result.

        Args:
            task: Completed/failed task.
            steps_passed: Number of steps that passed.
            total_steps: Total number of steps.

        Returns:
            The created TaskReport.
        """
        report = TaskReport(
            task_id=task.task_id,
            task_name=task.name,
            device_serial=task.assigned_device,
            worker_id=task.assigned_worker,
            status=task.status.value,
            started_at=task.started_at,
            completed_at=task.completed_at,
            duration=task.duration,
            steps_passed=steps_passed,
            total_steps=total_steps,
            error=task.last_error,
            retry_count=task.retry_count,
        )
        self._reports.append(report)
        logger.debug("Recorded report for task %s", task.task_id)
        return report

    def summary(self) -> dict:
        """Generate execution summary."""
        completed = sum(1 for r in self._reports if r.status == "completed")
        failed = sum(1 for r in self._reports if r.status in ("failed", "timeout"))
        total = len(self._reports)
        total_duration = sum(r.duration for r in self._reports)

        # Per-device stats
        device_stats: dict[str, dict] = {}
        for r in self._reports:
            if r.device_serial not in device_stats:
                device_stats[r.device_serial] = {
                    "completed": 0, "failed": 0, "total_duration": 0.0,
                }
            ds = device_stats[r.device_serial]
            ds["total_duration"] += r.duration
            if r.status == "completed":
                ds["completed"] += 1
            else:
                ds["failed"] += 1

        return {
            "total_tasks": total,
            "completed": completed,
            "failed": failed,
            "success_rate": f"{(completed / total * 100):.1f}%" if total > 0 else "N/A",
            "total_duration": f"{total_duration:.1f}s",
            "avg_duration": f"{(total_duration / total):.1f}s" if total > 0 else "N/A",
            "session_duration": f"{(time.time() - self._start_time):.1f}s",
            "device_stats": device_stats,
        }

    def save_report(self, filename: str = "") -> str:
        """Save reports to JSON file.

        Args:
            filename: Output filename. Auto-generated if empty.

        Returns:
            Path to the saved report file.
        """
        if not filename:
            ts = time.strftime("%Y%m%d_%H%M%S")
            filename = f"report_{ts}.json"

        filepath = self._reports_dir / filename

        data = {
            "generated_at": time.strftime("%Y-%m-%d %H:%M:%S"),
            "summary": self.summary(),
            "reports": [
                {
                    "task_id": r.task_id,
                    "task_name": r.task_name,
                    "device_serial": r.device_serial,
                    "worker_id": r.worker_id,
                    "status": r.status,
                    "duration": round(r.duration, 2),
                    "steps_passed": r.steps_passed,
                    "total_steps": r.total_steps,
                    "error": r.error,
                    "retry_count": r.retry_count,
                }
                for r in self._reports
            ],
        }

        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)

        logger.info("Report saved to %s", filepath)
        return str(filepath)

    def get_reports(self, status: Optional[str] = None) -> list[TaskReport]:
        """Get reports, optionally filtered by status."""
        if status:
            return [r for r in self._reports if r.status == status]
        return list(self._reports)

    def clear(self) -> None:
        """Clear all reports."""
        self._reports.clear()

    @property
    def count(self) -> int:
        return len(self._reports)

    def __repr__(self) -> str:
        return f"TaskReporter(reports={len(self._reports)})"
