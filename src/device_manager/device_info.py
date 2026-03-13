"""
PhoneFarming - Device Info & Metadata Storage (T012)

Store and retrieve per-device metadata as JSON.
Provides a persistent inventory that survives restarts.
"""

from __future__ import annotations

import json
import logging
import time
from dataclasses import dataclass, field, asdict
from pathlib import Path
from typing import Optional

from src.core.config import DATA_DIR
from src.adb.adb_client import AdbClient
from src.adb.app_manager import AppManager

logger = logging.getLogger(__name__)

INVENTORY_FILE = DATA_DIR / "device_inventory.json"


@dataclass
class DeviceMetadata:
    """Complete metadata for a single device."""

    serial: str
    model: str = ""
    brand: str = ""
    android_version: str = ""
    sdk_version: str = ""
    connection_type: str = ""  # usb | tcp
    state: str = "unknown"     # available | busy | offline | error
    battery_level: int = -1
    screen_on: bool = False
    last_seen: float = 0.0     # unix timestamp
    assigned_task: str = ""    # current task_id if busy
    worker_id: str = ""        # assigned worker
    extra: dict = field(default_factory=dict)

    @property
    def is_available(self) -> bool:
        return self.state == "available"

    @property
    def is_online(self) -> bool:
        return self.state in ("available", "busy")

    @property
    def last_seen_str(self) -> str:
        if self.last_seen == 0:
            return "never"
        return time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(self.last_seen))


class DeviceInventory:
    """
    Persistent device inventory backed by a JSON file.

    Usage:
        inventory = DeviceInventory()
        inventory.refresh_device("R5CT1234XYZ")   # probe and store
        meta = inventory.get("R5CT1234XYZ")
        all_devices = inventory.list_all()
    """

    def __init__(self, inventory_path: Optional[Path] = None):
        self._path = inventory_path or INVENTORY_FILE
        self._devices: dict[str, DeviceMetadata] = {}
        self._load()

    # ── Persistence ────────────────────────────────────────────

    def _load(self) -> None:
        """Load inventory from disk."""
        if self._path.exists():
            try:
                data = json.loads(self._path.read_text(encoding="utf-8"))
                for serial, info in data.items():
                    self._devices[serial] = DeviceMetadata(**info)
                logger.debug("Loaded %d devices from inventory", len(self._devices))
            except (json.JSONDecodeError, TypeError) as exc:
                logger.warning("Corrupt inventory file, starting fresh: %s", exc)
                self._devices = {}

    def _save(self) -> None:
        """Persist inventory to disk."""
        self._path.parent.mkdir(parents=True, exist_ok=True)
        data = {s: asdict(m) for s, m in self._devices.items()}
        self._path.write_text(
            json.dumps(data, indent=2, default=str),
            encoding="utf-8",
        )

    # ── CRUD ───────────────────────────────────────────────────

    def get(self, serial: str) -> Optional[DeviceMetadata]:
        """Get metadata for a device."""
        return self._devices.get(serial)

    def set(self, serial: str, meta: DeviceMetadata) -> None:
        """Add or update a device."""
        self._devices[serial] = meta
        self._save()

    def remove(self, serial: str) -> None:
        """Remove a device from inventory."""
        self._devices.pop(serial, None)
        self._save()

    def list_all(self) -> list[DeviceMetadata]:
        """Return all devices."""
        return list(self._devices.values())

    def list_available(self) -> list[DeviceMetadata]:
        """Return only available devices."""
        return [d for d in self._devices.values() if d.is_available]

    def list_online(self) -> list[DeviceMetadata]:
        """Return all online devices (available + busy)."""
        return [d for d in self._devices.values() if d.is_online]

    # ── Probe & refresh ────────────────────────────────────────

    def refresh_device(self, serial: str) -> DeviceMetadata:
        """Query the device for its metadata and update inventory.

        Args:
            serial: Device serial number.

        Returns:
            Updated DeviceMetadata.
        """
        client = AdbClient(serial=serial)
        app_mgr = AppManager(client)

        # Determine connection type
        conn_type = "tcp" if ":" in serial else "usb"

        try:
            props = app_mgr.get_all_properties()
            battery = app_mgr.get_battery_level()
            screen_on = app_mgr.is_screen_on()

            meta = DeviceMetadata(
                serial=serial,
                model=props.model,
                brand=props.brand,
                android_version=props.android_version,
                sdk_version=props.sdk_version,
                connection_type=conn_type,
                state="available",
                battery_level=battery,
                screen_on=screen_on,
                last_seen=time.time(),
            )
        except Exception as exc:
            logger.warning("Failed to probe %s: %s", serial, exc)
            existing = self.get(serial)
            meta = existing or DeviceMetadata(serial=serial)
            meta.state = "error"
            meta.connection_type = conn_type
            meta.last_seen = time.time()

        self.set(serial, meta)
        logger.info("Refreshed device %s → %s", serial, meta.state)
        return meta

    def refresh_all(self, serials: list[str]) -> list[DeviceMetadata]:
        """Probe and refresh multiple devices.

        Args:
            serials: List of serial numbers.

        Returns:
            List of updated DeviceMetadata.
        """
        results = []
        for serial in serials:
            results.append(self.refresh_device(serial))
        return results

    def mark_offline(self, serial: str) -> None:
        """Mark a device as offline."""
        meta = self.get(serial)
        if meta:
            meta.state = "offline"
            meta.last_seen = time.time()
            self.set(serial, meta)

    def mark_busy(self, serial: str, task_id: str, worker_id: str = "") -> None:
        """Mark a device as busy with a task."""
        meta = self.get(serial)
        if meta:
            meta.state = "busy"
            meta.assigned_task = task_id
            meta.worker_id = worker_id
            meta.last_seen = time.time()
            self.set(serial, meta)

    def mark_available(self, serial: str) -> None:
        """Mark a device as available (release from task)."""
        meta = self.get(serial)
        if meta:
            meta.state = "available"
            meta.assigned_task = ""
            meta.worker_id = ""
            meta.last_seen = time.time()
            self.set(serial, meta)

    # ── Serialisation helpers ──────────────────────────────────

    def to_dict(self) -> dict:
        """Export inventory as plain dict."""
        return {s: asdict(m) for s, m in self._devices.items()}

    def __len__(self) -> int:
        return len(self._devices)

    def __repr__(self) -> str:
        return f"DeviceInventory(count={len(self)}, path={self._path})"
