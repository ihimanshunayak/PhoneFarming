"""
PhoneFarming - Device Discovery (T011)

Auto-detect all connected Android devices (USB + TCP)
and return a unified list of device serials.

Reference: STF/DeviceFarmer discovery pattern — poll ``adb devices``
periodically and diff against known inventory.
"""

from __future__ import annotations

import logging
from typing import Optional

from src.adb.adb_client import AdbClient, DeviceInfo

logger = logging.getLogger(__name__)


class DeviceDiscovery:
    """
    Detect all connected Android devices.

    Usage:
        discovery = DeviceDiscovery()
        devices = discovery.scan()               # list of DeviceInfo
        serials = discovery.get_online_serials()  # ["R5CT...", "192.168.1.5:5555"]
    """

    def __init__(self, adb_client: Optional[AdbClient] = None):
        self._client = adb_client or AdbClient()

    def scan(self) -> list[DeviceInfo]:
        """Scan for all connected devices.

        Returns:
            List of DeviceInfo (includes offline/unauthorized).
        """
        devices = self._client.list_devices()
        logger.info(
            "Scan: %d device(s) found [online=%d, offline=%d]",
            len(devices),
            sum(1 for d in devices if d.state == "device"),
            sum(1 for d in devices if d.state != "device"),
        )
        return devices

    def get_online_serials(self) -> list[str]:
        """Return serials of only online (state=device) devices."""
        return [d.serial for d in self.scan() if d.state == "device"]

    def get_offline_serials(self) -> list[str]:
        """Return serials of offline/unauthorized devices."""
        return [d.serial for d in self.scan() if d.state != "device"]

    def is_connected(self, serial: str) -> bool:
        """Check if a specific device is connected and online."""
        return serial in self.get_online_serials()

    def scan_usb_devices(self) -> list[DeviceInfo]:
        """Return devices connected via USB (non-IP serials)."""
        return [
            d for d in self.scan()
            if ":" not in d.serial and d.state == "device"
        ]

    def scan_tcp_devices(self) -> list[DeviceInfo]:
        """Return devices connected via TCP/IP (IP:port serials)."""
        return [
            d for d in self.scan()
            if ":" in d.serial and d.state == "device"
        ]

    def connect_tcp_device(self, ip: str, port: int = 5555) -> bool:
        """Attempt to connect to a device over TCP/IP.

        Args:
            ip:   Device IP address.
            port: ADB TCP port (default 5555).

        Returns:
            True if connection succeeded.
        """
        address = f"{ip}:{port}"
        result = self._client.connect(address)
        return "connected" in result.output.lower()

    def disconnect_tcp_device(self, ip: str, port: int = 5555) -> None:
        """Disconnect a TCP/IP device."""
        address = f"{ip}:{port}"
        self._client.disconnect(address)
        logger.info("Disconnected TCP device: %s", address)
