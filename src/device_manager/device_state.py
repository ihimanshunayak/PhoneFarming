"""
PhoneFarming - Device State Machine (T014 / T015)

Manages device lifecycle states and locking for task assignment.

States:
    AVAILABLE  →  device is free and ready for tasks
    BUSY       →  device is locked by a worker/task
    OFFLINE    →  device is not reachable
    ERROR      →  device failed health check or has issues
    MAINTENANCE → device is being reset/rebooted

Transitions:
    AVAILABLE → BUSY         (task assigned)
    BUSY → AVAILABLE         (task completed / released)
    BUSY → ERROR             (task failed, device issue)
    ANY → OFFLINE            (device disconnected)
    OFFLINE → AVAILABLE      (reconnected successfully)
    ERROR → MAINTENANCE      (manual/auto repair started)
    MAINTENANCE → AVAILABLE  (repair completed)
"""

from __future__ import annotations

import logging
import threading
import time
from enum import Enum
from typing import Optional

logger = logging.getLogger(__name__)


class DeviceState(str, Enum):
    """Device lifecycle states."""
    AVAILABLE = "available"
    BUSY = "busy"
    OFFLINE = "offline"
    ERROR = "error"
    MAINTENANCE = "maintenance"


# Valid state transitions
VALID_TRANSITIONS: dict[DeviceState, set[DeviceState]] = {
    DeviceState.AVAILABLE: {DeviceState.BUSY, DeviceState.OFFLINE, DeviceState.ERROR, DeviceState.MAINTENANCE},
    DeviceState.BUSY: {DeviceState.AVAILABLE, DeviceState.OFFLINE, DeviceState.ERROR},
    DeviceState.OFFLINE: {DeviceState.AVAILABLE, DeviceState.ERROR},
    DeviceState.ERROR: {DeviceState.MAINTENANCE, DeviceState.AVAILABLE, DeviceState.OFFLINE},
    DeviceState.MAINTENANCE: {DeviceState.AVAILABLE, DeviceState.ERROR, DeviceState.OFFLINE},
}


class InvalidTransitionError(Exception):
    """Raised when an invalid state transition is attempted."""
    def __init__(self, serial: str, current: DeviceState, target: DeviceState):
        super().__init__(
            f"Invalid transition for {serial}: {current.value} → {target.value}"
        )


class DeviceStateMachine:
    """
    Thread-safe state machine for a single device.

    Usage:
        sm = DeviceStateMachine("R5CT1234XYZ")
        sm.transition_to(DeviceState.BUSY, task_id="TSK-001")
        sm.transition_to(DeviceState.AVAILABLE)
    """

    def __init__(self, serial: str, initial_state: DeviceState = DeviceState.OFFLINE):
        self.serial = serial
        self._state = initial_state
        self._lock = threading.Lock()
        self._task_id: str = ""
        self._worker_id: str = ""
        self._last_transition: float = time.time()
        self._history: list[tuple[float, DeviceState, DeviceState]] = []

    @property
    def state(self) -> DeviceState:
        return self._state

    @property
    def task_id(self) -> str:
        return self._task_id

    @property
    def worker_id(self) -> str:
        return self._worker_id

    @property
    def is_available(self) -> bool:
        return self._state == DeviceState.AVAILABLE

    @property
    def is_busy(self) -> bool:
        return self._state == DeviceState.BUSY

    def transition_to(
        self,
        target: DeviceState,
        task_id: str = "",
        worker_id: str = "",
    ) -> None:
        """Transition to a new state (thread-safe).

        Args:
            target:    Target state.
            task_id:   Task ID (required when transitioning to BUSY).
            worker_id: Worker ID (optional).

        Raises:
            InvalidTransitionError: Transition not allowed.
        """
        with self._lock:
            if target not in VALID_TRANSITIONS.get(self._state, set()):
                raise InvalidTransitionError(self.serial, self._state, target)

            old = self._state
            self._state = target
            self._last_transition = time.time()
            self._history.append((time.time(), old, target))

            # Update task/worker assignment
            if target == DeviceState.BUSY:
                self._task_id = task_id
                self._worker_id = worker_id
            elif target == DeviceState.AVAILABLE:
                self._task_id = ""
                self._worker_id = ""

            logger.info(
                "[%s] State: %s → %s (task=%s, worker=%s)",
                self.serial, old.value, target.value, self._task_id, self._worker_id,
            )

    def try_lock(self, task_id: str, worker_id: str = "") -> bool:
        """Atomically try to lock the device for a task.

        Returns:
            True if successfully locked (AVAILABLE → BUSY).
            False if device was not available.
        """
        with self._lock:
            if self._state != DeviceState.AVAILABLE:
                return False
            self._state = DeviceState.BUSY
            self._task_id = task_id
            self._worker_id = worker_id
            self._last_transition = time.time()
            self._history.append(
                (time.time(), DeviceState.AVAILABLE, DeviceState.BUSY)
            )
            logger.info(
                "[%s] Locked for task=%s worker=%s",
                self.serial, task_id, worker_id,
            )
            return True

    def release(self) -> None:
        """Release the device (BUSY → AVAILABLE)."""
        self.transition_to(DeviceState.AVAILABLE)

    def get_history(self, last_n: int = 10) -> list[dict]:
        """Get recent state transition history."""
        return [
            {
                "timestamp": time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(ts)),
                "from": frm.value,
                "to": to.value,
            }
            for ts, frm, to in self._history[-last_n:]
        ]


class DeviceStateManager:
    """
    Manages state machines for all devices.

    Usage:
        mgr = DeviceStateManager()
        mgr.register("R5CT1234XYZ")
        mgr.lock_device("R5CT1234XYZ", "TSK-001")
        mgr.release_device("R5CT1234XYZ")
    """

    def __init__(self):
        self._machines: dict[str, DeviceStateMachine] = {}
        self._lock = threading.Lock()

    def register(
        self,
        serial: str,
        initial_state: DeviceState = DeviceState.AVAILABLE,
    ) -> DeviceStateMachine:
        """Register a device state machine."""
        with self._lock:
            if serial not in self._machines:
                sm = DeviceStateMachine(serial, initial_state)
                self._machines[serial] = sm
                logger.info("Registered device: %s (state=%s)", serial, initial_state.value)
            return self._machines[serial]

    def unregister(self, serial: str) -> None:
        """Remove a device state machine."""
        with self._lock:
            self._machines.pop(serial, None)

    def get(self, serial: str) -> Optional[DeviceStateMachine]:
        """Get state machine for a device."""
        return self._machines.get(serial)

    def lock_device(self, serial: str, task_id: str, worker_id: str = "") -> bool:
        """Try to lock a device for a task.

        Returns:
            True if locked successfully, False otherwise.
        """
        sm = self._machines.get(serial)
        if sm is None:
            logger.warning("Cannot lock unknown device: %s", serial)
            return False
        return sm.try_lock(task_id, worker_id)

    def release_device(self, serial: str) -> None:
        """Release a device."""
        sm = self._machines.get(serial)
        if sm:
            sm.release()

    def get_available_devices(self) -> list[str]:
        """Return serials of all available devices."""
        return [s for s, sm in self._machines.items() if sm.is_available]

    def get_busy_devices(self) -> list[str]:
        """Return serials of all busy devices."""
        return [s for s, sm in self._machines.items() if sm.is_busy]

    def get_all_states(self) -> dict[str, str]:
        """Return state of all registered devices."""
        return {s: sm.state.value for s, sm in self._machines.items()}

    def mark_offline(self, serial: str) -> None:
        """Mark a device as offline."""
        sm = self._machines.get(serial)
        if sm:
            try:
                sm.transition_to(DeviceState.OFFLINE)
            except InvalidTransitionError:
                logger.debug("Cannot transition %s to offline from %s", serial, sm.state)

    def __len__(self) -> int:
        return len(self._machines)
