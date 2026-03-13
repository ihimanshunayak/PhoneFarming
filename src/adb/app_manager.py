"""
PhoneFarming - App Manager (T009 / T010)

Install, uninstall, launch, and query Android applications.

Reference: AdbAutoPlayer uses ``monkey -p <pkg> -c ...`` for launching
and ``am force-stop`` for killing apps.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

from src.adb.adb_client import AdbClient, AdbResult

logger = logging.getLogger(__name__)


@dataclass
class DeviceProperties:
    """Parsed device properties (from ``getprop``)."""
    model: str
    brand: str
    manufacturer: str
    android_version: str
    sdk_version: str
    device_name: str
    serial_number: str
    build_fingerprint: str
    display_density: str
    screen_resolution: str
    locale: str


class AppManager:
    """
    Manage Android applications via ADB.

    Usage:
        client = AdbClient(serial="R5CT1234XYZ")
        apps = AppManager(client)

        apps.install("my_app.apk")
        apps.launch("com.example.app")
        apps.force_stop("com.example.app")
        apps.uninstall("com.example.app")
    """

    def __init__(self, client: AdbClient):
        self._client = client

    # ── T009: Install / Uninstall ──────────────────────────────

    def install(
        self,
        apk_path: str | Path,
        replace: bool = True,
        grant_permissions: bool = True,
        timeout: int = 120,
    ) -> AdbResult:
        """Install an APK on the device.

        Args:
            apk_path:          Local path to the APK file.
            replace:           Allow version code downgrade / replace.
            grant_permissions: Auto-grant all runtime permissions.
            timeout:           Timeout in seconds.

        Returns:
            AdbResult.
        """
        apk = Path(apk_path)
        if not apk.exists():
            raise FileNotFoundError(f"APK not found: {apk}")

        args = ["install"]
        if replace:
            args.append("-r")
        if grant_permissions:
            args.append("-g")
        args.append(str(apk))

        logger.info("Installing APK: %s", apk.name)
        return self._client.execute(args, timeout=timeout, check=True)

    def uninstall(
        self,
        package: str,
        keep_data: bool = False,
    ) -> AdbResult:
        """Uninstall a package.

        Args:
            package:   Package name (e.g. ``com.example.app``).
            keep_data: Keep app data and cache directories.
        """
        args = ["uninstall"]
        if keep_data:
            args.append("-k")
        args.append(package)

        logger.info("Uninstalling: %s", package)
        return self._client.execute(args, check=False)

    # ── Launch / Stop ──────────────────────────────────────────

    def launch(self, package: str) -> AdbResult:
        """Launch an app via monkey (simplest cross-device approach).

        Args:
            package: Package name.
        """
        cmd = (
            f"monkey -p {package} "
            f"-c android.intent.category.LAUNCHER 1"
        )
        logger.info("Launching: %s", package)
        result = self._client.shell(cmd, check=False)

        if "No activities found" in result.output:
            logger.error("No launchable activity for %s", package)
        return result

    def launch_activity(
        self,
        package: str,
        activity: str,
    ) -> AdbResult:
        """Launch a specific activity.

        Args:
            package:  Package name.
            activity: Activity class name (e.g. ``.MainActivity``).
        """
        component = f"{package}/{activity}"
        logger.info("Starting activity: %s", component)
        return self._client.shell(
            f"am start -n {component}", check=False
        )

    def force_stop(self, package: str) -> AdbResult:
        """Force-stop an app."""
        logger.info("Force stopping: %s", package)
        return self._client.shell(f"am force-stop {package}")

    def clear_data(self, package: str) -> AdbResult:
        """Clear all app data (like a fresh install)."""
        logger.info("Clearing data: %s", package)
        return self._client.shell(f"pm clear {package}")

    def get_current_app(self) -> Optional[str]:
        """Get the package name of the currently focused app.

        Returns:
            Package name string, or None.
        """
        result = self._client.shell(
            "dumpsys activity activities | grep mResumedActivity",
            check=False,
        )
        output = result.output
        if not output:
            return None

        # Parse: mResumedActivity: ActivityRecord{... com.example/.MainActivity ...}
        try:
            # Find package/activity pattern
            for part in output.split():
                if "/" in part and "." in part:
                    pkg = part.split("/")[0]
                    # Remove leading { if present
                    pkg = pkg.lstrip("{")
                    return pkg
        except (IndexError, ValueError):
            pass
        return None

    def is_installed(self, package: str) -> bool:
        """Check if a package is installed."""
        result = self._client.shell(f"pm list packages {package}", check=False)
        return f"package:{package}" in result.output

    def list_packages(
        self,
        third_party_only: bool = True,
    ) -> list[str]:
        """List installed packages.

        Args:
            third_party_only: If True, only list 3rd-party apps.

        Returns:
            List of package names.
        """
        flag = "-3" if third_party_only else ""
        result = self._client.shell(f"pm list packages {flag}", check=False)
        packages = []
        for line in result.output.splitlines():
            line = line.strip()
            if line.startswith("package:"):
                packages.append(line.replace("package:", ""))
        return sorted(packages)

    # ── T010: Device Properties ────────────────────────────────

    def get_prop(self, prop: str) -> str:
        """Get a single device property.

        Args:
            prop: Property key (e.g. ``ro.product.model``).

        Returns:
            Property value string.
        """
        result = self._client.shell(f"getprop {prop}", check=False)
        return result.output.strip()

    def get_all_properties(self) -> DeviceProperties:
        """Read key device properties and return structured data.

        Returns:
            DeviceProperties dataclass.
        """
        gp = self.get_prop

        # Get screen resolution
        wm_result = self._client.shell("wm size", check=False)
        resolution = ""
        for line in wm_result.output.splitlines():
            if "Physical size" in line:
                resolution = line.split(":")[-1].strip()
                break

        # Get display density
        density_result = self._client.shell("wm density", check=False)
        density = ""
        for line in density_result.output.splitlines():
            if "Physical density" in line:
                density = line.split(":")[-1].strip()
                break

        return DeviceProperties(
            model=gp("ro.product.model"),
            brand=gp("ro.product.brand"),
            manufacturer=gp("ro.product.manufacturer"),
            android_version=gp("ro.build.version.release"),
            sdk_version=gp("ro.build.version.sdk"),
            device_name=gp("ro.product.device"),
            serial_number=gp("ro.serialno"),
            build_fingerprint=gp("ro.build.fingerprint"),
            display_density=density,
            screen_resolution=resolution,
            locale=gp("persist.sys.locale") or gp("ro.product.locale"),
        )

    def get_battery_info(self) -> dict[str, str]:
        """Get battery information.

        Returns:
            Dict with battery keys like level, status, temperature, etc.
        """
        result = self._client.shell("dumpsys battery", check=False)
        info: dict[str, str] = {}
        for line in result.output.splitlines():
            line = line.strip()
            if ":" in line:
                key, _, value = line.partition(":")
                info[key.strip()] = value.strip()
        return info

    def get_battery_level(self) -> int:
        """Get current battery percentage.

        Returns:
            Battery level (0–100), or -1 on error.
        """
        info = self.get_battery_info()
        try:
            return int(info.get("level", "-1"))
        except ValueError:
            return -1

    def is_screen_on(self) -> bool:
        """Check if the device screen is on."""
        result = self._client.shell(
            "dumpsys power | grep 'Display Power'",
            check=False,
        )
        return "state=ON" in result.output

    def reboot(self, mode: str = "") -> AdbResult:
        """Reboot the device.

        Args:
            mode: Empty for normal reboot, ``recovery``, ``bootloader``.
        """
        args = ["reboot"]
        if mode:
            args.append(mode)
        logger.warning("Rebooting device %s (mode=%s)", self._client.serial, mode or "normal")
        return self._client.execute(args)
