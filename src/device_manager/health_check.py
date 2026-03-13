"""
PhoneFarming - Device Health Check (T013)

Periodically monitor battery, screen state, connectivity, and
flag unhealthy devices.

Reference: STF/DeviceFarmer health-check loop pattern.
"""

from __future__ import annotations

import logging
import time
from dataclasses import dataclass
from typing import Optional

from src.adb.adb_client import AdbClient
from src.adb.app_manager import AppManager

logger = logging.getLogger(__name__)


@dataclass
class HealthReport:
    """Health check result for a single device."""
    serial: str
    timestamp: float
    is_online: bool
    battery_level: int
    battery_status: str  # Charging | Discharging | Full | Not charging
    battery_temperature: float  # °C
    screen_on: bool
    current_app: str
    uptime: str
    errors: list[str]

    @property
    def is_healthy(self) -> bool:
        """Device is healthy if online, battery > 15%, and no errors."""
        return (
            self.is_online
            and self.battery_level > 15
            and len(self.errors) == 0
        )

    @property
    def summary(self) -> str:
        status = "✅ Healthy" if self.is_healthy else "❌ Unhealthy"
        return (
            f"[{self.serial}] {status} | "
            f"Battery: {self.battery_level}% ({self.battery_status}) | "
            f"Screen: {'ON' if self.screen_on else 'OFF'} | "
            f"App: {self.current_app or 'N/A'}"
        )


class HealthChecker:
    """
    Run health checks on Android devices.

    Usage:
        checker = HealthChecker()
        report = checker.check("R5CT1234XYZ")
        print(report.summary)
    """

    # Battery level thresholds
    BATTERY_CRITICAL = 5
    BATTERY_LOW = 15
    BATTERY_WARNING = 30

    def __init__(self):
        pass

    def check(self, serial: str) -> HealthReport:
        """Perform a full health check on a device.

        Args:
            serial: Device serial number.

        Returns:
            HealthReport with all health metrics.
        """
        client = AdbClient(serial=serial)
        app_mgr = AppManager(client)
        errors: list[str] = []
        is_online = True

        # ── Battery ────────────────────────────────────────────
        battery_level = -1
        battery_status = "unknown"
        battery_temp = 0.0

        try:
            battery_info = app_mgr.get_battery_info()
            battery_level = int(battery_info.get("level", "-1"))
            battery_status = battery_info.get("status", "unknown")
            raw_temp = battery_info.get("temperature", "0")
            battery_temp = int(raw_temp) / 10.0  # reported in tenths of °C

            # Map numeric status
            status_map = {
                "1": "Unknown",
                "2": "Charging",
                "3": "Discharging",
                "4": "Not charging",
                "5": "Full",
            }
            battery_status = status_map.get(battery_status, battery_status)

            if battery_level <= self.BATTERY_CRITICAL:
                errors.append(f"CRITICAL battery: {battery_level}%")
            elif battery_level <= self.BATTERY_LOW:
                errors.append(f"Low battery: {battery_level}%")

            if battery_temp > 45:
                errors.append(f"High temperature: {battery_temp}°C")

        except Exception as exc:
            is_online = False
            errors.append(f"Battery check failed: {exc}")

        # ── Screen ─────────────────────────────────────────────
        screen_on = False
        try:
            screen_on = app_mgr.is_screen_on()
        except Exception:
            pass

        # ── Current app ────────────────────────────────────────
        current_app = ""
        try:
            current_app = app_mgr.get_current_app() or ""
        except Exception:
            pass

        # ── Uptime ─────────────────────────────────────────────
        uptime = ""
        try:
            result = client.shell("uptime", check=False)
            uptime = result.output.strip()
        except Exception:
            pass

        # ── Connectivity test ──────────────────────────────────
        try:
            client.shell("echo ping", check=True)
        except Exception as exc:
            is_online = False
            errors.append(f"Connectivity test failed: {exc}")

        report = HealthReport(
            serial=serial,
            timestamp=time.time(),
            is_online=is_online,
            battery_level=battery_level,
            battery_status=battery_status,
            battery_temperature=battery_temp,
            screen_on=screen_on,
            current_app=current_app,
            uptime=uptime,
            errors=errors,
        )

        log_fn = logger.info if report.is_healthy else logger.warning
        log_fn(report.summary)

        return report

    def check_multiple(self, serials: list[str]) -> list[HealthReport]:
        """Run health check on multiple devices.

        Args:
            serials: List of device serial numbers.

        Returns:
            List of HealthReport.
        """
        reports = []
        for serial in serials:
            try:
                reports.append(self.check(serial))
            except Exception as exc:
                logger.error("Health check failed for %s: %s", serial, exc)
                reports.append(
                    HealthReport(
                        serial=serial,
                        timestamp=time.time(),
                        is_online=False,
                        battery_level=-1,
                        battery_status="unknown",
                        battery_temperature=0.0,
                        screen_on=False,
                        current_app="",
                        uptime="",
                        errors=[f"Health check exception: {exc}"],
                    )
                )
        return reports
