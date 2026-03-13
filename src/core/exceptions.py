"""
PhoneFarming - Custom Exceptions

Centralised exception hierarchy so every module raises
consistent, meaningful errors.
"""


class PhoneFarmError(Exception):
    """Base exception for all PhoneFarming errors."""
    pass


# ── ADB Exceptions ──────────────────────────────────────────────

class AdbError(PhoneFarmError):
    """Generic ADB error (retryable)."""
    pass


class AdbNotFoundError(PhoneFarmError):
    """ADB binary not found in PATH."""
    pass


class AdbCommandError(AdbError):
    """ADB shell command returned non-zero exit code."""

    def __init__(self, command: str, returncode: int, stderr: str):
        self.command = command
        self.returncode = returncode
        self.stderr = stderr
        super().__init__(
            f"ADB command failed (rc={returncode}): {command}\n{stderr}"
        )


class AdbTimeoutError(AdbError):
    """ADB command timed out."""
    pass


class DeviceNotFoundError(AdbError):
    """Target device serial is not connected."""

    def __init__(self, serial: str):
        self.serial = serial
        super().__init__(f"Device not found: {serial}")


class DeviceOfflineError(AdbError):
    """Device is connected but in offline state."""

    def __init__(self, serial: str):
        self.serial = serial
        super().__init__(f"Device offline: {serial}")


# ── Device Manager Exceptions ───────────────────────────────────

class DeviceBusyError(PhoneFarmError):
    """Device is currently locked / assigned to another task."""

    def __init__(self, serial: str):
        self.serial = serial
        super().__init__(f"Device is busy: {serial}")


class DeviceHealthError(PhoneFarmError):
    """Device failed health check."""
    pass


# ── Vision Exceptions ───────────────────────────────────────────

class TemplateNotFoundError(PhoneFarmError):
    """Template image file does not exist."""
    pass


class MatchNotFoundError(PhoneFarmError):
    """Template match confidence below threshold."""
    pass


class OcrError(PhoneFarmError):
    """OCR text extraction failed."""
    pass


# ── Task Queue Exceptions ───────────────────────────────────────

class TaskQueueError(PhoneFarmError):
    """Generic task queue error."""
    pass


class TaskNotFoundError(PhoneFarmError):
    """Task ID not found in queue / store."""

    def __init__(self, task_id: str):
        self.task_id = task_id
        super().__init__(f"Task not found: {task_id}")


class TaskTimeoutError(PhoneFarmError):
    """Task execution exceeded timeout."""
    pass


# ── Worker Exceptions ───────────────────────────────────────────

class WorkerError(PhoneFarmError):
    """Generic worker error."""
    pass


class WorkerBusyError(WorkerError):
    """Worker is already processing a task."""
    pass
