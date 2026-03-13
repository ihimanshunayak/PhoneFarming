"""
PhoneFarming - Screenshot Module (T007)

Capture device screenshots via ADB and return them as file or bytes.

Reference: AdbAutoPlayer uses ``screencap -p`` via shell stream
to get raw PNG bytes.  We use ``exec-out screencap -p`` which is
more reliable for binary data (avoids LF→CRLF issues on Windows).
"""

from __future__ import annotations

import logging
import time
from pathlib import Path
from typing import Optional

from src.core.config import SCREENSHOTS_DIR
from src.adb.adb_client import AdbClient

logger = logging.getLogger(__name__)


class Screenshot:
    """
    Capture screenshots from an Android device.

    Usage:
        client = AdbClient(serial="R5CT1234XYZ")
        ss = Screenshot(client)

        # Save to file
        path = ss.capture()                      # auto-named
        path = ss.capture("login_screen.png")    # custom name

        # Get raw PNG bytes (for OpenCV pipeline)
        png_bytes = ss.capture_bytes()
    """

    def __init__(self, client: AdbClient, output_dir: Optional[Path | str] = None):
        self._client = client
        self._output_dir = Path(output_dir) if output_dir else SCREENSHOTS_DIR
        self._output_dir.mkdir(parents=True, exist_ok=True)

    def capture_bytes(self, timeout: int = 15) -> bytes:
        """Capture screenshot and return raw PNG bytes.

        This is the preferred method for the vision pipeline as it
        avoids disk I/O.  Feed the result directly to OpenCV:

            import cv2, numpy as np
            img = cv2.imdecode(
                np.frombuffer(png_bytes, np.uint8),
                cv2.IMREAD_COLOR
            )

        Returns:
            Raw PNG file bytes.

        Raises:
            AdbCommandError: Screenshot command failed.
        """
        logger.debug("Capturing screenshot (bytes)")
        data = self._client.execute_raw(
            ["exec-out", "screencap", "-p"],
            timeout=timeout,
        )

        if len(data) < 100:
            raise RuntimeError(
                f"Screenshot too small ({len(data)} bytes) — device may be off"
            )

        logger.debug("Screenshot captured: %d bytes", len(data))
        return data

    def capture(
        self,
        filename: Optional[str] = None,
        timeout: int = 15,
    ) -> Path:
        """Capture screenshot and save to disk.

        Args:
            filename: Output file name (default: timestamp-based).
            timeout:  ADB command timeout.

        Returns:
            Path to the saved PNG file.
        """
        if filename is None:
            serial = self._client.serial or "device"
            ts = time.strftime("%Y%m%d_%H%M%S")
            filename = f"{serial}_{ts}.png"

        out_path = self._output_dir / filename
        png_bytes = self.capture_bytes(timeout=timeout)
        out_path.write_bytes(png_bytes)

        logger.info("Screenshot saved: %s (%d bytes)", out_path, len(png_bytes))
        return out_path

    def capture_to_device(
        self,
        device_path: str = "/sdcard/screenshot.png",
    ) -> str:
        """Capture screenshot on the device filesystem.

        Useful when you need to avoid pulling large files over USB.

        Args:
            device_path: Path on the device to save the screenshot.

        Returns:
            The device path.
        """
        self._client.shell(f"screencap -p {device_path}")
        logger.debug("Screenshot saved on device: %s", device_path)
        return device_path

    def capture_multiple(
        self,
        count: int = 5,
        interval: float = 1.0,
    ) -> list[Path]:
        """Capture multiple screenshots with a delay between each.

        Useful for monitoring screen changes over time.

        Args:
            count:    Number of screenshots.
            interval: Seconds between captures.

        Returns:
            List of paths to saved files.
        """
        paths: list[Path] = []
        for i in range(count):
            path = self.capture()
            paths.append(path)
            if i < count - 1:
                time.sleep(interval)
        return paths
