"""
Tests for src.core.exceptions — Exception hierarchy.
"""

import pytest
from src.core.exceptions import (
    PhoneFarmError,
    AdbError,
    AdbNotFoundError,
    AdbCommandError,
    AdbTimeoutError,
    DeviceNotFoundError,
    DeviceOfflineError,
    DeviceBusyError,
    DeviceHealthError,
    TemplateNotFoundError,
    MatchNotFoundError,
    OcrError,
    TaskQueueError,
    TaskNotFoundError,
    TaskTimeoutError,
    WorkerError,
    WorkerBusyError,
)


class TestExceptionHierarchy:
    """Verify all custom exceptions descend from PhoneFarmError."""

    @pytest.mark.parametrize("exc_cls", [
        AdbError,
        AdbNotFoundError,
        AdbCommandError,
        AdbTimeoutError,
        DeviceNotFoundError,
        DeviceOfflineError,
        DeviceBusyError,
        DeviceHealthError,
        TemplateNotFoundError,
        MatchNotFoundError,
        OcrError,
        TaskQueueError,
        TaskNotFoundError,
        TaskTimeoutError,
        WorkerError,
        WorkerBusyError,
    ])
    def test_inherits_from_base(self, exc_cls):
        assert issubclass(exc_cls, PhoneFarmError)

    def test_adb_command_error_attributes(self):
        exc = AdbCommandError("adb shell ls", 1, "permission denied")
        assert exc.command == "adb shell ls"
        assert exc.returncode == 1
        assert exc.stderr == "permission denied"
        assert "rc=1" in str(exc)

    def test_device_not_found_serial(self):
        exc = DeviceNotFoundError("R5CT1234XYZ")
        assert exc.serial == "R5CT1234XYZ"
        assert "R5CT1234XYZ" in str(exc)

    def test_device_offline_serial(self):
        exc = DeviceOfflineError("R5CT1234XYZ")
        assert exc.serial == "R5CT1234XYZ"
        assert "offline" in str(exc).lower()

    def test_device_busy_serial(self):
        exc = DeviceBusyError("R5CT1234XYZ")
        assert exc.serial == "R5CT1234XYZ"
        assert "busy" in str(exc).lower()

    def test_task_not_found_id(self):
        exc = TaskNotFoundError("TSK-abc123")
        assert exc.task_id == "TSK-abc123"
        assert "TSK-abc123" in str(exc)

    def test_phonefarm_base_is_exception(self):
        assert issubclass(PhoneFarmError, Exception)

    def test_adb_error_is_retryable_base(self):
        """AdbError subtypes should all be catchable via AdbError."""
        assert issubclass(AdbCommandError, AdbError)
        assert issubclass(AdbTimeoutError, AdbError)
        assert issubclass(DeviceNotFoundError, AdbError)
        assert issubclass(DeviceOfflineError, AdbError)

    def test_worker_busy_inherits_worker_error(self):
        assert issubclass(WorkerBusyError, WorkerError)

    def test_raise_and_catch(self):
        with pytest.raises(PhoneFarmError):
            raise AdbCommandError("test", 2, "err")

        with pytest.raises(AdbError):
            raise DeviceNotFoundError("XYZ")
