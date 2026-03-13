"""
PhoneFarming - UI Automation Actions (T025 / T026)

High-level UI actions: tap element, scroll until found,
smart tap by template or text.

Bridges vision (find element) → ADB (perform action).
"""

from __future__ import annotations

import logging
import random
import time
from typing import Optional

from src.adb.adb_client import AdbClient
from src.adb.input_controller import InputController
from src.vision.template_matcher import TemplateMatcher, MatchResult
from src.vision.ocr_engine import OcrEngine
from src.vision.screen_analyzer import ScreenAnalyzer

logger = logging.getLogger(__name__)


class UIActions:
    """
    High-level UI automation combining vision + input.

    Usage:
        ui = UIActions("R5CT1234XYZ")
        ui.tap_template("ok_button.png")
        ui.tap_text("Accept")
        ui.scroll_until_template("target_item.png")
    """

    def __init__(
        self,
        serial: str,
        template_dir: str = "templates",
    ):
        self.serial = serial
        self._client = AdbClient(serial=serial)
        self._input = InputController(self._client)
        self._analyzer = ScreenAnalyzer(serial, template_dir=template_dir)
        self._matcher = TemplateMatcher(template_dir=template_dir)
        self._ocr = OcrEngine()

    # ── Tap by template ────────────────────────────────────────

    def tap_template(
        self,
        template: str,
        threshold: float = 0.85,
        timeout: float = 10.0,
        random_offset: int = 5,
        delay_after: float = 0.5,
    ) -> MatchResult:
        """Find a template on screen and tap its centre.

        Args:
            template:      Template image name.
            threshold:     Confidence threshold.
            timeout:       Seconds to wait for template.
            random_offset: Random pixel offset for human-like taps.
            delay_after:   Wait after tap.

        Returns:
            MatchResult of the tapped element.

        Raises:
            MatchNotFoundError: Template not found.
        """
        result = self._analyzer.wait_for_template(
            template, timeout=timeout, threshold=threshold
        )
        cx, cy = result.center
        if random_offset > 0:
            cx += random.randint(-random_offset, random_offset)
            cy += random.randint(-random_offset, random_offset)

        self._input.tap(cx, cy)
        logger.info("Tapped template '%s' at (%d, %d)", template, cx, cy)

        if delay_after > 0:
            time.sleep(delay_after)

        return result

    # ── Tap by text ────────────────────────────────────────────

    def tap_text(
        self,
        text: str,
        timeout: float = 10.0,
        random_offset: int = 5,
        delay_after: float = 0.5,
    ) -> None:
        """Find text on screen and tap it.

        Args:
            text:          Text to find.
            timeout:       Seconds to wait.
            random_offset: Random pixel offset.
            delay_after:   Wait after tap.

        Raises:
            OcrError: Text not found.
        """
        result = self._ocr.wait_for_text(
            text, self._analyzer.capture, timeout=timeout
        )
        cx, cy = result.center
        if random_offset > 0:
            cx += random.randint(-random_offset, random_offset)
            cy += random.randint(-random_offset, random_offset)

        self._input.tap(cx, cy)
        logger.info("Tapped text '%s' at (%d, %d)", text, cx, cy)

        if delay_after > 0:
            time.sleep(delay_after)

    # ── Tap coordinates ────────────────────────────────────────

    def tap(
        self,
        x: int, y: int,
        delay_after: float = 0.3,
    ) -> None:
        """Tap at specific coordinates."""
        self._input.tap(x, y)
        if delay_after > 0:
            time.sleep(delay_after)

    def long_press(
        self,
        x: int, y: int,
        duration_ms: int = 1000,
        delay_after: float = 0.3,
    ) -> None:
        """Long press at coordinates."""
        self._input.long_press(x, y, duration_ms)
        if delay_after > 0:
            time.sleep(delay_after)

    # ── Scroll ─────────────────────────────────────────────────

    def scroll_down(self, distance: int = 500, duration_ms: int = 300) -> None:
        """Scroll down (swipe up)."""
        self._input.swipe_up(distance=distance, duration_ms=duration_ms)
        time.sleep(0.3)

    def scroll_up(self, distance: int = 500, duration_ms: int = 300) -> None:
        """Scroll up (swipe down)."""
        self._input.swipe_down(distance=distance, duration_ms=duration_ms)
        time.sleep(0.3)

    def scroll_left(self, distance: int = 400, duration_ms: int = 300) -> None:
        """Scroll left."""
        self._input.swipe_left(distance=distance, duration_ms=duration_ms)
        time.sleep(0.3)

    def scroll_right(self, distance: int = 400, duration_ms: int = 300) -> None:
        """Scroll right."""
        self._input.swipe_right(distance=distance, duration_ms=duration_ms)
        time.sleep(0.3)

    # ── Scroll until found ─────────────────────────────────────

    def scroll_until_template(
        self,
        template: str,
        max_scrolls: int = 10,
        direction: str = "down",
        threshold: float = 0.85,
        scroll_distance: int = 500,
    ) -> Optional[MatchResult]:
        """Scroll until a template is found.

        Args:
            template:        Template to find.
            max_scrolls:     Maximum scroll attempts.
            direction:       "down" | "up" | "left" | "right".
            threshold:       Match confidence.
            scroll_distance: Pixels per scroll.

        Returns:
            MatchResult if found, None if max scrolls reached.
        """
        scroll_fn = {
            "down": self.scroll_down,
            "up": self.scroll_up,
            "left": self.scroll_left,
            "right": self.scroll_right,
        }.get(direction, self.scroll_down)

        for attempt in range(max_scrolls):
            screenshot = self._analyzer.capture()
            result = self._matcher.find(template, screenshot, threshold=threshold)
            if result:
                logger.info(
                    "Found template '%s' after %d scrolls", template, attempt
                )
                return result

            scroll_fn(distance=scroll_distance)

        logger.warning(
            "Template '%s' not found after %d scrolls", template, max_scrolls
        )
        return None

    def scroll_until_text(
        self,
        text: str,
        max_scrolls: int = 10,
        direction: str = "down",
    ) -> bool:
        """Scroll until text is found.

        Returns:
            True if text was found.
        """
        scroll_fn = {
            "down": self.scroll_down,
            "up": self.scroll_up,
        }.get(direction, self.scroll_down)

        for attempt in range(max_scrolls):
            screenshot = self._analyzer.capture()
            result = self._ocr.find_text(text, screenshot)
            if result:
                logger.info("Found text '%s' after %d scrolls", text, attempt)
                return True
            scroll_fn()

        return False

    # ── Type text ──────────────────────────────────────────────

    def type_text(
        self,
        text: str,
        clear_first: bool = False,
        delay_after: float = 0.3,
    ) -> None:
        """Type text into focused field.

        Args:
            text:        Text to type.
            clear_first: Clear the field first (Ctrl+A, Delete).
            delay_after: Wait after typing.
        """
        if clear_first:
            self._input.keyevent("KEYCODE_MOVE_HOME")
            time.sleep(0.1)
            # Select all
            self._client.shell(
                "input keyevent --longpress 123",  # KEYCODE_MOVE_END with shift
                check=False,
            )
            time.sleep(0.1)
            self._input.keyevent("KEYCODE_DEL")
            time.sleep(0.2)

        self._input.text(text)
        if delay_after > 0:
            time.sleep(delay_after)

    # ── Navigation helpers ─────────────────────────────────────

    def press_back(self, delay: float = 0.5) -> None:
        """Press back button."""
        self._input.back()
        time.sleep(delay)

    def press_home(self, delay: float = 0.5) -> None:
        """Press home button."""
        self._input.home()
        time.sleep(delay)

    def press_recent(self, delay: float = 0.5) -> None:
        """Press recent apps button."""
        self._input.keyevent("KEYCODE_APP_SWITCH")
        time.sleep(delay)

    def press_enter(self, delay: float = 0.3) -> None:
        """Press enter/OK."""
        self._input.enter()
        time.sleep(delay)
