"""
PhoneFarming - Auto-Reconnect Logic (T016 / T017)

Detect disconnected devices and attempt automatic reconnection.
Also provides device reset flows (clear cache, reboot).

Reference: STF provider reconnect loop + AdbAutoPlayer retry decorator.
"""

from __future__ import annotations

import logging
import time
from typing import Optional

from src.adb.adb_client import AdbClient
from src.adb.app_manager import AppManager
from src.device_manager.discovery import DeviceDiscovery
from src.device_manager.device_info import DeviceInventory
from src.device_manager.device_state import DeviceStateManager, DeviceState

logger = logging.getLogger(__name__)


class AutoReconnect:
    """
    Auto-reconnect logic for disconnected devices.

    Monitors known devices and attempts reconnection
    when they go offline.

    Usage:
        reconnect = AutoReconnect(inventory, state_mgr)
        reconnect.check_and_reconnect()
    """

    MAX_RECONNECT_ATTEMPTS = 3
    RECONNECT_DELAY = 5  # seconds between attempts

    def __init__(
        self,
        inventory: DeviceInventory,
        state_manager: DeviceStateManager,
        discovery: Optional[DeviceDiscovery] = None,
    ):
        self._inventory = inventory
        self._state_mgr = state_manager
        self._discovery = discovery or DeviceDiscovery()
        self._reconnect_counts: dict[str, int] = {}

    def check_and_reconnect(self) -> dict[str, str]:
        """Check all known devices and reconnect offline ones.

        Returns:
            Dict mapping serial → result ("reconnected" | "still_offline" | "online").
        """
        results: dict[str, str] = {}
        known_devices = self._inventory.list_all()
        online_serials = set(self._discovery.get_online_serials())

        for meta in known_devices:
            serial = meta.serial

            if serial in online_serials:
                # Device is online
                if meta.state == "offline":
                    self._state_mgr.get(serial)
                    sm = self._state_mgr.get(serial)
                    if sm:
                        try:
                            sm.transition_to(DeviceState.AVAILABLE)
                        except Exception:
                            pass
                    self._inventory.mark_available(serial)
                    logger.info("Device %s came back online", serial)
                self._reconnect_counts.pop(serial, None)
                results[serial] = "online"

            else:
                # Device is offline — attempt reconnection
                results[serial] = self._attempt_reconnect(serial, meta.connection_type)

        return results

    def _attempt_reconnect(self, serial: str, connection_type: str) -> str:
        """Attempt to reconnect a single offline device.

        Args:
            serial:          Device serial.
            connection_type: ``usb`` or ``tcp``.

        Returns:
            ``"reconnected"`` or ``"still_offline"``.
        """
        count = self._reconnect_counts.get(serial, 0)

        if count >= self.MAX_RECONNECT_ATTEMPTS:
            logger.warning(
                "Device %s: max reconnect attempts (%d) reached, giving up",
                serial, self.MAX_RECONNECT_ATTEMPTS,
            )
            self._state_mgr.mark_offline(serial)
            self._inventory.mark_offline(serial)
            return "still_offline"

        self._reconnect_counts[serial] = count + 1
        logger.info(
            "Reconnect attempt %d/%d for %s (%s)",
            count + 1, self.MAX_RECONNECT_ATTEMPTS, serial, connection_type,
        )

        if connection_type == "tcp":
            return self._reconnect_tcp(serial)
        else:
            return self._reconnect_usb(serial)

    def _reconnect_tcp(self, serial: str) -> str:
        """Reconnect a TCP/IP device."""
        client = AdbClient()
        try:
            result = client.connect(serial)
            if "connected" in result.output.lower():
                logger.info("TCP device %s reconnected", serial)
                self._reconnect_counts.pop(serial, None)
                self._inventory.refresh_device(serial)
                return "reconnected"
        except Exception as exc:
            logger.debug("TCP reconnect failed for %s: %s", serial, exc)

        self._inventory.mark_offline(serial)
        return "still_offline"

    def _reconnect_usb(self, serial: str) -> str:
        """Reconnect a USB device (limited — just verify presence)."""
        discovery = DeviceDiscovery()
        if discovery.is_connected(serial):
            logger.info("USB device %s reconnected", serial)
            self._reconnect_counts.pop(serial, None)
            self._inventory.refresh_device(serial)
            return "reconnected"

        self._inventory.mark_offline(serial)
        return "still_offline"

    def reset_reconnect_counter(self, serial: str) -> None:
        """Reset the reconnection attempt counter for a device."""
        self._reconnect_counts.pop(serial, None)


class DeviceReset:
    """
    Reset flows for devices (T017).

    Clean up device state for a fresh start: clear app data,
    uninstall test apps, reboot.

    Usage:
        reset = DeviceReset()
        reset.soft_reset("R5CT1234XYZ")
        reset.hard_reset("R5CT1234XYZ")
    """

    def __init__(self):
        pass

    def soft_reset(
        self,
        serial: str,
        packages_to_clear: Optional[list[str]] = None,
    ) -> dict[str, str]:
        """Soft reset: clear app data without rebooting.

        Args:
            serial:             Device serial.
            packages_to_clear:  List of packages to clear data for.

        Returns:
            Dict of results per action.
        """
        client = AdbClient(serial=serial)
        app_mgr = AppManager(client)
        results: dict[str, str] = {}

        # Clear specified app data
        if packages_to_clear:
            for pkg in packages_to_clear:
                try:
                    app_mgr.clear_data(pkg)
                    results[f"clear_{pkg}"] = "success"
                except Exception as exc:
                    results[f"clear_{pkg}"] = f"failed: {exc}"

        # Kill all background apps
        try:
            client.shell("am kill-all", check=False)
            results["kill_all"] = "success"
        except Exception:
            results["kill_all"] = "failed"

        # Clear temp files
        try:
            client.shell("rm -rf /sdcard/Download/tmp_*", check=False)
            results["clear_temp"] = "success"
        except Exception:
            results["clear_temp"] = "failed"

        logger.info("Soft reset completed for %s: %s", serial, results)
        return results

    def hard_reset(
        self,
        serial: str,
        packages_to_uninstall: Optional[list[str]] = None,
    ) -> dict[str, str]:
        """Hard reset: uninstall apps, clear data, reboot.

        Args:
            serial:                 Device serial.
            packages_to_uninstall:  List of packages to fully uninstall.

        Returns:
            Dict of results per action.
        """
        client = AdbClient(serial=serial)
        app_mgr = AppManager(client)
        results: dict[str, str] = {}

        # Uninstall specified packages
        if packages_to_uninstall:
            for pkg in packages_to_uninstall:
                try:
                    app_mgr.uninstall(pkg)
                    results[f"uninstall_{pkg}"] = "success"
                except Exception as exc:
                    results[f"uninstall_{pkg}"] = f"failed: {exc}"

        # Reboot device
        try:
            app_mgr.reboot()
            results["reboot"] = "initiated"
        except Exception as exc:
            results["reboot"] = f"failed: {exc}"

        logger.info("Hard reset completed for %s: %s", serial, results)
        return results

    def wake_and_unlock(self, serial: str) -> None:
        """Wake up screen and dismiss lock screen (swipe up).

        Works for devices without PIN/pattern lock.
        """
        client = AdbClient(serial=serial)
        app_mgr = AppManager(client)

        if not app_mgr.is_screen_on():
            client.shell("input keyevent 224")   # WAKEUP
            time.sleep(0.5)

        # Swipe up to dismiss lock screen
        client.shell("input swipe 540 1800 540 800 300")
        logger.info("Device %s woken up and unlocked", serial)
