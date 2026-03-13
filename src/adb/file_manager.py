"""
PhoneFarming - File Manager (T008)

Push / pull files and directories between host and Android device.
"""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Optional

from src.adb.adb_client import AdbClient, AdbResult

logger = logging.getLogger(__name__)


class FileManager:
    """
    Transfer files to/from an Android device via ADB.

    Usage:
        client = AdbClient(serial="R5CT1234XYZ")
        fm = FileManager(client)

        fm.push("app.apk", "/sdcard/app.apk")
        fm.pull("/sdcard/log.txt", "local_log.txt")
    """

    def __init__(self, client: AdbClient):
        self._client = client

    # ── Push (host → device) ───────────────────────────────────

    def push(
        self,
        local_path: str | Path,
        device_path: str,
        timeout: int = 120,
    ) -> AdbResult:
        """Push a file from the host to the device.

        Args:
            local_path:  Path to the local file.
            device_path: Destination path on the device.
            timeout:     Timeout in seconds (default 120 for large files).

        Returns:
            AdbResult.

        Raises:
            FileNotFoundError: Local file does not exist.
            AdbCommandError:   Push command failed.
        """
        local = Path(local_path)
        if not local.exists():
            raise FileNotFoundError(f"Local file not found: {local}")

        logger.info("Push: %s → %s", local, device_path)
        return self._client.execute(
            ["push", str(local), device_path],
            timeout=timeout,
            check=True,
        )

    def push_multiple(
        self,
        files: dict[str | Path, str],
        timeout: int = 120,
    ) -> list[AdbResult]:
        """Push multiple files.

        Args:
            files: Mapping of ``{local_path: device_path}``.

        Returns:
            List of AdbResult.
        """
        results = []
        for local, remote in files.items():
            results.append(self.push(local, remote, timeout=timeout))
        return results

    # ── Pull (device → host) ──────────────────────────────────

    def pull(
        self,
        device_path: str,
        local_path: str | Path,
        timeout: int = 120,
    ) -> AdbResult:
        """Pull a file from the device to the host.

        Args:
            device_path: Source path on the device.
            local_path:  Destination path on the host.
            timeout:     Timeout in seconds.

        Returns:
            AdbResult.
        """
        local = Path(local_path)
        local.parent.mkdir(parents=True, exist_ok=True)

        logger.info("Pull: %s → %s", device_path, local)
        return self._client.execute(
            ["pull", device_path, str(local)],
            timeout=timeout,
            check=True,
        )

    # ── Device filesystem helpers ─────────────────────────────

    def list_dir(self, device_path: str) -> list[str]:
        """List files in a device directory.

        Returns:
            List of filenames.
        """
        result = self._client.shell(f"ls {device_path}", check=False)
        if not result.success:
            return []
        return [f for f in result.output.splitlines() if f.strip()]

    def file_exists(self, device_path: str) -> bool:
        """Check if a file exists on the device."""
        result = self._client.shell(
            f'[ -e "{device_path}" ] && echo EXISTS || echo MISSING',
            check=False,
        )
        return "EXISTS" in result.output

    def mkdir(self, device_path: str) -> AdbResult:
        """Create a directory on the device (with -p)."""
        return self._client.shell(f"mkdir -p {device_path}")

    def remove(self, device_path: str, recursive: bool = False) -> AdbResult:
        """Remove a file or directory on the device."""
        flag = "-rf" if recursive else "-f"
        logger.info("Remove: %s %s", flag, device_path)
        return self._client.shell(f"rm {flag} {device_path}")

    def get_file_size(self, device_path: str) -> int:
        """Get file size in bytes on the device.

        Returns:
            File size in bytes, or -1 if file doesn't exist.
        """
        result = self._client.shell(
            f"stat -c %s {device_path}", check=False
        )
        try:
            return int(result.output.strip())
        except ValueError:
            return -1
