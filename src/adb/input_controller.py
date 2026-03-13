"""
PhoneFarming - Input Controller (T004 / T005 / T006)

Simulates user input on Android devices via ADB shell commands:
  - tap, swipe, text, keyevent, long-press

Reference: AdbAutoPlayer's AdbController.tap / swipe / hold pattern.
"""

from __future__ import annotations

import logging
import random
import time
from typing import Optional

from src.adb.adb_client import AdbClient, AdbResult

logger = logging.getLogger(__name__)


class InputController:
    """
    Simulate touch & keyboard input on an Android device.

    Usage:
        client = AdbClient(serial="R5CT1234XYZ")
        inp = InputController(client)
        inp.tap(540, 1200)
        inp.swipe(540, 1500, 540, 500, duration=300)
        inp.text("hello world")
    """

    def __init__(self, client: AdbClient):
        self._client = client

    # ── T004: Tap ───────────────────────────────────────────────

    def tap(
        self,
        x: int,
        y: int,
        duration_ms: int = 0,
    ) -> AdbResult:
        """Tap the screen at (x, y).

        Args:
            x:           X coordinate.
            y:           Y coordinate.
            duration_ms: If > 0 uses ``swipe`` with same start/end for long-press.

        Returns:
            AdbResult from the shell command.
        """
        if duration_ms > 0:
            cmd = f"input swipe {x} {y} {x} {y} {duration_ms}"
        else:
            cmd = f"input tap {x} {y}"

        logger.debug("Tap (%d, %d) duration=%dms", x, y, duration_ms)
        return self._client.shell(cmd)

    def tap_random_offset(
        self,
        x: int,
        y: int,
        offset: int = 5,
    ) -> AdbResult:
        """Tap with a small random offset to appear more human-like.

        Args:
            x:      Center X coordinate.
            y:      Center Y coordinate.
            offset: Maximum pixel offset in each direction.
        """
        rx = x + random.randint(-offset, offset)
        ry = y + random.randint(-offset, offset)
        return self.tap(rx, ry)

    def long_press(
        self,
        x: int,
        y: int,
        duration_ms: int = 1000,
    ) -> AdbResult:
        """Long-press at (x, y).

        Implemented as a zero-distance swipe with duration.
        """
        logger.debug("Long press (%d, %d) for %dms", x, y, duration_ms)
        return self._client.shell(
            f"input swipe {x} {y} {x} {y} {duration_ms}"
        )

    def double_tap(
        self,
        x: int,
        y: int,
        interval: float = 0.1,
    ) -> None:
        """Double-tap at (x, y) with a short interval."""
        self.tap(x, y)
        time.sleep(interval)
        self.tap(x, y)

    # ── T005: Swipe ─────────────────────────────────────────────

    def swipe(
        self,
        x1: int,
        y1: int,
        x2: int,
        y2: int,
        duration_ms: int = 300,
    ) -> AdbResult:
        """Swipe from (x1,y1) to (x2,y2).

        Args:
            x1, y1:      Start coordinates.
            x2, y2:      End coordinates.
            duration_ms: Swipe duration in milliseconds.
        """
        cmd = f"input swipe {x1} {y1} {x2} {y2} {duration_ms}"
        logger.debug(
            "Swipe (%d,%d)->(%d,%d) %dms", x1, y1, x2, y2, duration_ms
        )
        return self._client.shell(cmd)

    def swipe_up(
        self,
        x: Optional[int] = None,
        sy: int = 1500,
        ey: int = 500,
        duration_ms: int = 300,
    ) -> AdbResult:
        """Swipe up (scroll down content)."""
        _x = x or 540
        return self.swipe(_x, sy, _x, ey, duration_ms)

    def swipe_down(
        self,
        x: Optional[int] = None,
        sy: int = 500,
        ey: int = 1500,
        duration_ms: int = 300,
    ) -> AdbResult:
        """Swipe down (scroll up content)."""
        _x = x or 540
        return self.swipe(_x, sy, _x, ey, duration_ms)

    def swipe_left(
        self,
        y: Optional[int] = None,
        sx: int = 900,
        ex: int = 100,
        duration_ms: int = 300,
    ) -> AdbResult:
        """Swipe left."""
        _y = y or 960
        return self.swipe(sx, _y, ex, _y, duration_ms)

    def swipe_right(
        self,
        y: Optional[int] = None,
        sx: int = 100,
        ex: int = 900,
        duration_ms: int = 300,
    ) -> AdbResult:
        """Swipe right."""
        _y = y or 960
        return self.swipe(sx, _y, ex, _y, duration_ms)

    # ── T006: Text input ────────────────────────────────────────

    def text(self, content: str) -> AdbResult:
        """Type text on the device.

        Spaces are escaped automatically. For special characters
        consider using ``keyevent`` instead.

        Args:
            content: Text to type.
        """
        # ADB input text requires spaces to be escaped
        escaped = content.replace(" ", "%s")
        escaped = escaped.replace("&", "\\&")
        escaped = escaped.replace("<", "\\<")
        escaped = escaped.replace(">", "\\>")
        escaped = escaped.replace("(", "\\(")
        escaped = escaped.replace(")", "\\)")
        escaped = escaped.replace("|", "\\|")
        escaped = escaped.replace(";", "\\;")
        escaped = escaped.replace("'", "\\'")
        escaped = escaped.replace('"', '\\"')

        logger.debug("Input text: %s", content)
        return self._client.shell(f'input text "{escaped}"')

    # ── Key events ─────────────────────────────────────────────

    def keyevent(self, keycode: int | str) -> AdbResult:
        """Send a key event.

        Args:
            keycode: Android keycode (int or name string).
                     e.g. 3 (HOME), 4 (BACK), 24 (VOLUME_UP), 66 (ENTER)
        """
        logger.debug("Keyevent: %s", keycode)
        return self._client.shell(f"input keyevent {keycode}")

    def press_home(self) -> AdbResult:
        """Press HOME button."""
        return self.keyevent(3)

    def press_back(self) -> AdbResult:
        """Press BACK button."""
        return self.keyevent(4)

    def press_enter(self) -> AdbResult:
        """Press ENTER key."""
        return self.keyevent(66)

    def press_power(self) -> AdbResult:
        """Press POWER button."""
        return self.keyevent(26)

    def press_volume_up(self) -> AdbResult:
        """Press VOLUME UP."""
        return self.keyevent(24)

    def press_volume_down(self) -> AdbResult:
        """Press VOLUME DOWN."""
        return self.keyevent(25)

    def press_tab(self) -> AdbResult:
        """Press TAB key."""
        return self.keyevent(61)

    def press_delete(self) -> AdbResult:
        """Press DELETE (backspace)."""
        return self.keyevent(67)

    def open_recent_apps(self) -> AdbResult:
        """Open recent apps overview."""
        return self.keyevent(187)

    def wake_screen(self) -> AdbResult:
        """Wake up the screen (WAKEUP keyevent)."""
        return self.keyevent(224)

    def sleep_screen(self) -> AdbResult:
        """Turn off screen (SLEEP keyevent)."""
        return self.keyevent(223)
