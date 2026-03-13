"""
PhoneFarming - Task Script Engine (T029 / T030 / T031 / T032)

Define, load, and execute automation scripts (task definitions).
A task script is a sequence of steps describing what to do on a device.

Supports:
  - JSON/YAML task definitions
  - Step types: tap, type, wait, scroll, launch, conditional, loop
  - Error recovery & retry
  - Step-level logging
"""

from __future__ import annotations

import json
import logging
import time
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
from typing import Any, Optional

from src.automation.ui_actions import UIActions
from src.automation.app_navigator import AppNavigator
from src.core.exceptions import TaskTimeoutError

logger = logging.getLogger(__name__)


class StepType(str, Enum):
    """Supported step types."""
    TAP_TEMPLATE = "tap_template"
    TAP_TEXT = "tap_text"
    TAP_COORDS = "tap"
    TYPE_TEXT = "type"
    WAIT_TEMPLATE = "wait_template"
    WAIT_TEXT = "wait_text"
    SCROLL = "scroll"
    LAUNCH_APP = "launch_app"
    CLOSE_APP = "close_app"
    PRESS_BACK = "back"
    PRESS_HOME = "home"
    SLEEP = "sleep"
    SCREENSHOT = "screenshot"
    DISMISS_POPUP = "dismiss_popup"
    CONDITIONAL = "if_template"
    LOOP = "loop"


class StepStatus(str, Enum):
    PENDING = "pending"
    RUNNING = "running"
    SUCCESS = "success"
    FAILED = "failed"
    SKIPPED = "skipped"


@dataclass
class StepResult:
    """Result of executing a single step."""
    step_index: int
    step_type: str
    status: StepStatus
    duration: float = 0.0
    error: str = ""
    details: dict = field(default_factory=dict)


@dataclass
class TaskScript:
    """A complete task script definition."""
    name: str
    description: str = ""
    package: str = ""      # target app package
    version: str = "1.0"
    steps: list[dict] = field(default_factory=list)
    max_retries: int = 1
    timeout: float = 300.0  # total task timeout in seconds

    @classmethod
    def from_json(cls, path: str | Path) -> "TaskScript":
        """Load a task script from JSON file."""
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        return cls(
            name=data.get("name", Path(path).stem),
            description=data.get("description", ""),
            package=data.get("package", ""),
            version=data.get("version", "1.0"),
            steps=data.get("steps", []),
            max_retries=data.get("max_retries", 1),
            timeout=data.get("timeout", 300.0),
        )

    def to_json(self, path: str | Path) -> None:
        """Save task script to JSON file."""
        data = {
            "name": self.name,
            "description": self.description,
            "package": self.package,
            "version": self.version,
            "steps": self.steps,
            "max_retries": self.max_retries,
            "timeout": self.timeout,
        }
        Path(path).write_text(
            json.dumps(data, indent=2), encoding="utf-8"
        )


@dataclass
class TaskExecutionResult:
    """Result of executing a complete task."""
    task_name: str
    serial: str
    success: bool
    total_steps: int
    completed_steps: int
    failed_steps: int
    skipped_steps: int
    duration: float
    step_results: list[StepResult] = field(default_factory=list)
    error: str = ""
    attempt: int = 1


class TaskScriptEngine:
    """
    Execute task scripts on a device.

    Usage:
        engine = TaskScriptEngine("R5CT1234XYZ")
        script = TaskScript.from_json("tasks/daily_rewards.json")
        result = engine.execute(script)
        print(f"Success: {result.success}")
    """

    def __init__(
        self,
        serial: str,
        template_dir: str = "templates",
    ):
        self.serial = serial
        self._ui = UIActions(serial, template_dir=template_dir)
        self._nav = AppNavigator(serial, template_dir=template_dir)

    def execute(
        self,
        script: TaskScript,
        on_step_complete: Optional[callable] = None,
    ) -> TaskExecutionResult:
        """Execute a task script with retry support.

        Args:
            script:           TaskScript to execute.
            on_step_complete: Callback after each step.

        Returns:
            TaskExecutionResult.
        """
        for attempt in range(1, script.max_retries + 1):
            logger.info(
                "Executing task '%s' on %s (attempt %d/%d)",
                script.name, self.serial, attempt, script.max_retries,
            )

            result = self._run_steps(script, attempt, on_step_complete)

            if result.success:
                return result

            if attempt < script.max_retries:
                logger.warning(
                    "Task '%s' failed, retrying (%d/%d)",
                    script.name, attempt, script.max_retries,
                )
                time.sleep(2)

        return result

    def _run_steps(
        self,
        script: TaskScript,
        attempt: int,
        on_step_complete: Optional[callable],
    ) -> TaskExecutionResult:
        """Run all steps in a script."""
        start_time = time.time()
        step_results: list[StepResult] = []
        completed = 0
        failed = 0
        skipped = 0

        for i, step in enumerate(script.steps):
            # Timeout check
            elapsed = time.time() - start_time
            if elapsed > script.timeout:
                logger.error("Task '%s' timed out after %.1fs", script.name, elapsed)
                return TaskExecutionResult(
                    task_name=script.name,
                    serial=self.serial,
                    success=False,
                    total_steps=len(script.steps),
                    completed_steps=completed,
                    failed_steps=failed + 1,
                    skipped_steps=len(script.steps) - i - 1,
                    duration=elapsed,
                    step_results=step_results,
                    error=f"Timeout after {elapsed:.1f}s",
                    attempt=attempt,
                )

            step_start = time.time()
            step_type = step.get("action", step.get("type", "unknown"))

            try:
                details = self._execute_step(step)
                step_result = StepResult(
                    step_index=i,
                    step_type=step_type,
                    status=StepStatus.SUCCESS,
                    duration=time.time() - step_start,
                    details=details,
                )
                completed += 1
            except Exception as exc:
                step_result = StepResult(
                    step_index=i,
                    step_type=step_type,
                    status=StepStatus.FAILED,
                    duration=time.time() - step_start,
                    error=str(exc),
                )
                failed += 1

                # Check if step is optional
                if step.get("optional", False):
                    step_result.status = StepStatus.SKIPPED
                    skipped += 1
                    failed -= 1
                    logger.info("Optional step %d skipped: %s", i, exc)
                else:
                    logger.error("Step %d failed: %s", i, exc)
                    step_results.append(step_result)
                    return TaskExecutionResult(
                        task_name=script.name,
                        serial=self.serial,
                        success=False,
                        total_steps=len(script.steps),
                        completed_steps=completed,
                        failed_steps=failed,
                        skipped_steps=len(script.steps) - i - 1,
                        duration=time.time() - start_time,
                        step_results=step_results,
                        error=str(exc),
                        attempt=attempt,
                    )

            step_results.append(step_result)
            if on_step_complete:
                on_step_complete(step_result)

        return TaskExecutionResult(
            task_name=script.name,
            serial=self.serial,
            success=True,
            total_steps=len(script.steps),
            completed_steps=completed,
            failed_steps=failed,
            skipped_steps=skipped,
            duration=time.time() - start_time,
            step_results=step_results,
            attempt=attempt,
        )

    def _execute_step(self, step: dict) -> dict:
        """Execute a single step.

        Returns:
            Details dict.
        """
        action = step.get("action", step.get("type", ""))
        details: dict[str, Any] = {}

        if action == StepType.TAP_TEMPLATE:
            result = self._ui.tap_template(
                step["template"],
                threshold=step.get("threshold", 0.85),
                timeout=step.get("timeout", 10),
            )
            details = {"x": result.x, "y": result.y, "confidence": result.confidence}

        elif action == StepType.TAP_TEXT:
            self._ui.tap_text(step["text"], timeout=step.get("timeout", 10))
            details = {"text": step["text"]}

        elif action == StepType.TAP_COORDS:
            self._ui.tap(step["x"], step["y"])
            details = {"x": step["x"], "y": step["y"]}

        elif action == StepType.TYPE_TEXT:
            self._ui.type_text(
                step["text"],
                clear_first=step.get("clear_first", False),
            )
            details = {"text": step["text"]}

        elif action == StepType.WAIT_TEMPLATE:
            self._nav.wait_for_screen(
                step["template"],
                timeout=step.get("timeout", 30),
            )
            details = {"template": step["template"]}

        elif action == StepType.WAIT_TEXT:
            self._ui._ocr.wait_for_text(
                step["text"],
                self._ui._analyzer.capture,
                timeout=step.get("timeout", 30),
            )
            details = {"text": step["text"]}

        elif action == StepType.SCROLL:
            direction = step.get("direction", "down")
            distance = step.get("distance", 500)
            scroll_fn = {
                "down": self._ui.scroll_down,
                "up": self._ui.scroll_up,
                "left": self._ui.scroll_left,
                "right": self._ui.scroll_right,
            }.get(direction, self._ui.scroll_down)
            scroll_fn(distance=distance)
            details = {"direction": direction, "distance": distance}

        elif action == StepType.LAUNCH_APP:
            self._nav.launch_app(
                step["package"],
                activity=step.get("activity"),
                wait_template=step.get("wait_template"),
            )
            details = {"package": step["package"]}

        elif action == StepType.CLOSE_APP:
            self._nav.close_app(step["package"])
            details = {"package": step["package"]}

        elif action == StepType.PRESS_BACK:
            self._ui.press_back()

        elif action == StepType.PRESS_HOME:
            self._ui.press_home()

        elif action == StepType.SLEEP:
            duration = step.get("duration", 1.0)
            time.sleep(duration)
            details = {"duration": duration}

        elif action == StepType.DISMISS_POPUP:
            count = self._nav.dismiss_popups(
                step.get("templates", []),
                max_attempts=step.get("max_attempts", 3),
            )
            details = {"dismissed": count}

        elif action == StepType.CONDITIONAL:
            # If template exists, execute "then" steps, else "else" steps
            screenshot = self._ui._analyzer.capture()
            result = self._ui._analyzer.find_template(
                step["template"], screenshot=screenshot
            )
            branch = step.get("then", []) if result else step.get("else", [])
            for sub_step in branch:
                self._execute_step(sub_step)
            details = {"condition_met": result is not None}

        elif action == StepType.LOOP:
            count = step.get("count", 1)
            for loop_i in range(count):
                for sub_step in step.get("steps", []):
                    self._execute_step(sub_step)
            details = {"iterations": count}

        else:
            logger.warning("Unknown step action: %s", action)

        return details
