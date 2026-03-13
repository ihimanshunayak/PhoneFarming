"""
PhoneFarming - ADB Client (T001 / T002 / T003)

Low-level ADB wrapper using subprocess.
Every other ADB module builds on top of this client.

Reference: AdbAutoPlayer's AdbDeviceWrapper pattern — subprocess with
retry, timeout, and structured error handling.
"""

from __future__ import annotations

import logging
import shutil
import subprocess
from dataclasses import dataclass, field
from typing import Optional

from src.core.config import ADB_PATH, ADB_DEFAULT_TIMEOUT
from src.core.exceptions import (
    AdbCommandError,
    AdbNotFoundError,
    AdbTimeoutError,
    DeviceNotFoundError,
    DeviceOfflineError,
)

logger = logging.getLogger(__name__)


# ── T001: ADB binary discovery & validation ────────────────────


def find_adb_binary() -> str:
    """Locate ADB binary on the system.

    Checks the configured ADB_PATH first, then falls back to
    searching the system PATH.

    Returns:
        Absolute path to the ADB executable.

    Raises:
        AdbNotFoundError: ADB binary cannot be found.
    """
    # 1. Check configured path
    resolved = shutil.which(ADB_PATH)
    if resolved:
        logger.debug("ADB found at configured path: %s", resolved)
        return resolved

    # 2. Fallback — search common names
    for name in ("adb", "adb.exe"):
        resolved = shutil.which(name)
        if resolved:
            logger.debug("ADB found in system PATH: %s", resolved)
            return resolved

    raise AdbNotFoundError(
        "ADB binary not found. Install Android SDK Platform-Tools and "
        "ensure 'adb' is in your system PATH."
    )


# ── Data classes ────────────────────────────────────────────────


@dataclass
class AdbResult:
    """Result of an ADB command execution."""
    stdout: str
    stderr: str
    returncode: int
    command: str

    @property
    def success(self) -> bool:
        return self.returncode == 0

    @property
    def output(self) -> str:
        """Return stdout stripped of trailing whitespace."""
        return self.stdout.strip()


@dataclass
class DeviceInfo:
    """Basic info returned by `adb devices -l`."""
    serial: str
    state: str  # device | offline | unauthorized | no permissions
    product: str = ""
    model: str = ""
    device: str = ""
    transport_id: str = ""


# ── T003: Core ADB command executor ────────────────────────────


class AdbClient:
    """
    Thin subprocess wrapper around ADB.

    Usage:
        client = AdbClient()                       # auto-detect adb
        client = AdbClient(serial="R5CT1234XYZ")   # target specific device

    All public methods return ``AdbResult`` or raise on fatal errors.
    """

    def __init__(
        self,
        serial: Optional[str] = None,
        adb_binary: Optional[str] = None,
        timeout: int = ADB_DEFAULT_TIMEOUT,
    ):
        self._adb = adb_binary or find_adb_binary()
        self._serial = serial
        self._timeout = timeout

    # ── properties ──────────────────────────────────────────────

    @property
    def serial(self) -> Optional[str]:
        return self._serial

    @serial.setter
    def serial(self, value: str):
        self._serial = value

    # ── low-level execute ───────────────────────────────────────

    def _build_cmd(self, args: list[str]) -> list[str]:
        """Build the full ADB command list."""
        cmd = [self._adb]
        if self._serial:
            cmd += ["-s", self._serial]
        cmd += args
        return cmd

    def execute(
        self,
        args: list[str],
        timeout: Optional[int] = None,
        check: bool = False,
    ) -> AdbResult:
        """Execute an arbitrary ADB command.

        Args:
            args:    Command parts after ``adb [-s serial]``.
            timeout: Per-command timeout in seconds (default: class default).
            check:   If True raise ``AdbCommandError`` on non-zero exit.

        Returns:
            AdbResult with stdout, stderr, returncode.

        Raises:
            AdbTimeoutError:  Command exceeded timeout.
            AdbCommandError:  Non-zero exit and ``check=True``.
        """
        cmd = self._build_cmd(args)
        cmd_str = " ".join(cmd)
        _timeout = timeout or self._timeout

        logger.debug("ADB exec: %s (timeout=%ss)", cmd_str, _timeout)

        try:
            proc = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=_timeout,
            )
        except subprocess.TimeoutExpired:
            raise AdbTimeoutError(
                f"ADB command timed out after {_timeout}s: {cmd_str}"
            )
        except FileNotFoundError:
            raise AdbNotFoundError(f"ADB binary not found: {self._adb}")

        result = AdbResult(
            stdout=proc.stdout,
            stderr=proc.stderr,
            returncode=proc.returncode,
            command=cmd_str,
        )

        if check and not result.success:
            raise AdbCommandError(cmd_str, proc.returncode, proc.stderr)

        return result

    def execute_raw(
        self,
        args: list[str],
        timeout: Optional[int] = None,
    ) -> bytes:
        """Execute ADB command and return raw bytes (for screenshots).

        Args:
            args:    Command parts.
            timeout: Timeout in seconds.

        Returns:
            Raw stdout bytes.
        """
        cmd = self._build_cmd(args)
        _timeout = timeout or self._timeout

        try:
            proc = subprocess.run(
                cmd,
                capture_output=True,
                timeout=_timeout,
            )
        except subprocess.TimeoutExpired:
            raise AdbTimeoutError(
                f"ADB command timed out after {_timeout}s: {' '.join(cmd)}"
            )

        if proc.returncode != 0:
            raise AdbCommandError(
                " ".join(cmd), proc.returncode, proc.stderr.decode(errors="replace")
            )

        return proc.stdout

    # ── T003: Shell command shortcut ────────────────────────────

    def shell(
        self,
        command: str,
        timeout: Optional[int] = None,
        check: bool = True,
    ) -> AdbResult:
        """Run ``adb shell <command>`` on the target device.

        Args:
            command: Shell command string.
            timeout: Timeout in seconds.
            check:   Raise on non-zero exit.

        Returns:
            AdbResult.
        """
        return self.execute(
            ["shell", command],
            timeout=timeout,
            check=check,
        )

    # ── T002: Device listing & detection ────────────────────────

    def list_devices(self) -> list[DeviceInfo]:
        """List all connected ADB devices.

        Parses output of ``adb devices -l`` and returns structured info.

        Returns:
            List of DeviceInfo objects.
        """
        result = self.execute(["devices", "-l"], check=True)
        devices: list[DeviceInfo] = []

        for line in result.stdout.strip().splitlines()[1:]:
            line = line.strip()
            if not line or line.startswith("*"):
                continue

            parts = line.split()
            if len(parts) < 2:
                continue

            serial = parts[0]
            state = parts[1]

            # Parse extended info: product:xxx model:xxx device:xxx transport_id:xxx
            extras: dict[str, str] = {}
            for part in parts[2:]:
                if ":" in part:
                    key, _, value = part.partition(":")
                    extras[key] = value

            devices.append(
                DeviceInfo(
                    serial=serial,
                    state=state,
                    product=extras.get("product", ""),
                    model=extras.get("model", ""),
                    device=extras.get("device", ""),
                    transport_id=extras.get("transport_id", ""),
                )
            )

        logger.info("Found %d device(s)", len(devices))
        return devices

    def get_device_serials(self) -> list[str]:
        """Return serial numbers of all *online* devices."""
        return [
            d.serial for d in self.list_devices()
            if d.state == "device"
        ]

    def wait_for_device(self, timeout: int = 60) -> AdbResult:
        """Block until a device is available."""
        return self.execute(
            ["wait-for-device"],
            timeout=timeout,
            check=True,
        )

    def validate_device(self) -> None:
        """Verify the target device is connected and online.

        Raises:
            DeviceNotFoundError: Serial not in device list.
            DeviceOfflineError: Device present but offline/unauthorized.
        """
        if not self._serial:
            return  # No specific target

        devices = self.list_devices()
        for d in devices:
            if d.serial == self._serial:
                if d.state == "device":
                    return
                raise DeviceOfflineError(self._serial)

        raise DeviceNotFoundError(self._serial)

    # ── ADB server management ──────────────────────────────────

    def start_server(self) -> AdbResult:
        """Start the ADB server daemon."""
        return self.execute(["start-server"])

    def kill_server(self) -> AdbResult:
        """Kill the ADB server daemon."""
        return self.execute(["kill-server"])

    def restart_server(self) -> None:
        """Kill and restart ADB server."""
        self.kill_server()
        self.start_server()
        logger.info("ADB server restarted")

    # ── Connection helpers ─────────────────────────────────────

    def connect(self, address: str) -> AdbResult:
        """Connect to a device over TCP/IP.

        Args:
            address: ``<ip>:<port>`` of the device (e.g. ``192.168.1.100:5555``).
        """
        result = self.execute(["connect", address], check=False)
        if "connected" in result.stdout.lower():
            logger.info("Connected to %s", address)
        else:
            logger.warning("Connect result: %s", result.output)
        return result

    def disconnect(self, address: str = "") -> AdbResult:
        """Disconnect TCP/IP device(s)."""
        args = ["disconnect"]
        if address:
            args.append(address)
        return self.execute(args)

    # ── dunder ─────────────────────────────────────────────────

    def __repr__(self) -> str:
        return f"AdbClient(serial={self._serial!r}, adb={self._adb!r})"
