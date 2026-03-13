"""
Tests for src.device_manager.device_state — DeviceStateMachine, DeviceStateManager.
"""

import pytest
from src.device_manager.device_state import (
    DeviceState,
    DeviceStateMachine,
    DeviceStateManager,
    InvalidTransitionError,
    VALID_TRANSITIONS,
)


class TestDeviceState:
    """DeviceState enum."""

    def test_five_states(self):
        assert len(DeviceState) == 5

    def test_state_values(self):
        assert DeviceState.AVAILABLE.value == "available"
        assert DeviceState.BUSY.value == "busy"
        assert DeviceState.OFFLINE.value == "offline"
        assert DeviceState.ERROR.value == "error"
        assert DeviceState.MAINTENANCE.value == "maintenance"


class TestValidTransitions:
    """Transition map is sane."""

    def test_available_can_go_busy(self):
        assert DeviceState.BUSY in VALID_TRANSITIONS[DeviceState.AVAILABLE]

    def test_busy_can_go_available(self):
        assert DeviceState.AVAILABLE in VALID_TRANSITIONS[DeviceState.BUSY]

    def test_offline_can_reconnect(self):
        assert DeviceState.AVAILABLE in VALID_TRANSITIONS[DeviceState.OFFLINE]

    def test_error_can_go_maintenance(self):
        assert DeviceState.MAINTENANCE in VALID_TRANSITIONS[DeviceState.ERROR]

    def test_all_states_have_transitions(self):
        for state in DeviceState:
            assert state in VALID_TRANSITIONS


class TestDeviceStateMachine:
    """Single device state machine."""

    def test_initial_state(self, device_state_machine):
        assert device_state_machine.state == DeviceState.AVAILABLE
        assert device_state_machine.serial == "TEST-DEVICE-001"

    def test_transition_to_busy(self, device_state_machine):
        device_state_machine.transition_to(
            DeviceState.BUSY, task_id="TSK-001", worker_id="WRK-001"
        )
        assert device_state_machine.state == DeviceState.BUSY
        assert device_state_machine.task_id == "TSK-001"
        assert device_state_machine.worker_id == "WRK-001"

    def test_transition_back_to_available(self, device_state_machine):
        device_state_machine.transition_to(DeviceState.BUSY, task_id="TSK-001")
        device_state_machine.transition_to(DeviceState.AVAILABLE)
        assert device_state_machine.state == DeviceState.AVAILABLE
        assert device_state_machine.task_id == ""
        assert device_state_machine.worker_id == ""

    def test_invalid_transition_raises(self, device_state_machine):
        # AVAILABLE → MAINTENANCE may or may not be valid — check map
        sm = DeviceStateMachine("X", DeviceState.OFFLINE)
        with pytest.raises(InvalidTransitionError):
            sm.transition_to(DeviceState.BUSY)

    def test_is_available_property(self, device_state_machine):
        assert device_state_machine.is_available is True
        device_state_machine.transition_to(DeviceState.BUSY, task_id="T1")
        assert device_state_machine.is_available is False

    def test_is_busy_property(self, device_state_machine):
        assert device_state_machine.is_busy is False
        device_state_machine.transition_to(DeviceState.BUSY, task_id="T1")
        assert device_state_machine.is_busy is True

    def test_try_lock_success(self, device_state_machine):
        locked = device_state_machine.try_lock("TSK-001", "WRK-001")
        assert locked is True
        assert device_state_machine.state == DeviceState.BUSY
        assert device_state_machine.task_id == "TSK-001"

    def test_try_lock_fails_when_busy(self, device_state_machine):
        device_state_machine.try_lock("TSK-001")
        locked = device_state_machine.try_lock("TSK-002")
        assert locked is False
        # First lock should still be held
        assert device_state_machine.task_id == "TSK-001"

    def test_release(self, device_state_machine):
        device_state_machine.try_lock("TSK-001")
        device_state_machine.release()
        assert device_state_machine.state == DeviceState.AVAILABLE

    def test_history_tracking(self, device_state_machine):
        device_state_machine.transition_to(DeviceState.BUSY, task_id="T1")
        device_state_machine.transition_to(DeviceState.AVAILABLE)
        history = device_state_machine.get_history()
        assert len(history) == 2
        assert history[0]["from"] == "available"
        assert history[0]["to"] == "busy"
        assert history[1]["from"] == "busy"
        assert history[1]["to"] == "available"

    def test_offline_transition(self):
        sm = DeviceStateMachine("X", DeviceState.AVAILABLE)
        sm.transition_to(DeviceState.OFFLINE)
        assert sm.state == DeviceState.OFFLINE
        sm.transition_to(DeviceState.AVAILABLE)
        assert sm.state == DeviceState.AVAILABLE


class TestInvalidTransitionError:
    """Exception details."""

    def test_error_message(self):
        exc = InvalidTransitionError("DEV-001", DeviceState.OFFLINE, DeviceState.BUSY)
        assert "DEV-001" in str(exc)
        assert "offline" in str(exc)
        assert "busy" in str(exc)


class TestDeviceStateManager:
    """Multi-device state manager."""

    def test_register(self, device_state_manager):
        assert len(device_state_manager) == 2

    def test_register_idempotent(self, device_state_manager):
        sm1 = device_state_manager.register("DEVICE-A")
        assert len(device_state_manager) == 2
        assert sm1 is not None

    def test_unregister(self, device_state_manager):
        device_state_manager.unregister("DEVICE-A")
        assert len(device_state_manager) == 1
        assert device_state_manager.get("DEVICE-A") is None

    def test_get(self, device_state_manager):
        sm = device_state_manager.get("DEVICE-A")
        assert sm is not None
        assert sm.serial == "DEVICE-A"

    def test_get_unknown(self, device_state_manager):
        assert device_state_manager.get("NOPE") is None

    def test_lock_device(self, device_state_manager):
        locked = device_state_manager.lock_device("DEVICE-A", "TSK-001")
        assert locked is True
        sm = device_state_manager.get("DEVICE-A")
        assert sm.is_busy is True

    def test_lock_unknown_device(self, device_state_manager):
        locked = device_state_manager.lock_device("UNKNOWN", "TSK-001")
        assert locked is False

    def test_release_device(self, device_state_manager):
        device_state_manager.lock_device("DEVICE-A", "TSK-001")
        device_state_manager.release_device("DEVICE-A")
        sm = device_state_manager.get("DEVICE-A")
        assert sm.is_available is True

    def test_get_available_devices(self, device_state_manager):
        avail = device_state_manager.get_available_devices()
        assert set(avail) == {"DEVICE-A", "DEVICE-B"}

        device_state_manager.lock_device("DEVICE-A", "TSK-001")
        avail = device_state_manager.get_available_devices()
        assert avail == ["DEVICE-B"]

    def test_get_busy_devices(self, device_state_manager):
        assert device_state_manager.get_busy_devices() == []
        device_state_manager.lock_device("DEVICE-B", "TSK-002")
        assert device_state_manager.get_busy_devices() == ["DEVICE-B"]

    def test_get_all_states(self, device_state_manager):
        states = device_state_manager.get_all_states()
        assert states["DEVICE-A"] == "available"
        assert states["DEVICE-B"] == "available"

    def test_mark_offline(self, device_state_manager):
        device_state_manager.mark_offline("DEVICE-A")
        sm = device_state_manager.get("DEVICE-A")
        assert sm.state == DeviceState.OFFLINE
