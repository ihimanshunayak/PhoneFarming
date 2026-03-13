"""
PhoneFarming - Screen Analyzer (T022)

High-level screen analysis combining template matching, OCR,
and colour detection. Provides region-of-interest helpers.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Optional

import cv2
import numpy as np

from src.adb.adb_client import AdbClient
from src.adb.screenshot import Screenshot as ScreenshotCapture
from src.vision.template_matcher import TemplateMatcher, MatchResult
from src.vision.ocr_engine import OcrEngine, OcrResult
from src.vision.color_detector import ColorDetector, ColorMatch
from src.vision.image_preprocessor import ImagePreprocessor

logger = logging.getLogger(__name__)


@dataclass
class ScreenRegion:
    """Named region of interest on a device screen."""
    name: str
    x: int
    y: int
    width: int
    height: int

    @property
    def as_tuple(self) -> tuple[int, int, int, int]:
        return (self.x, self.y, self.width, self.height)


# ── Common screen regions for 1080x1920 (portrait) ────────────
REGIONS_1080x1920 = {
    "status_bar": ScreenRegion("status_bar", 0, 0, 1080, 80),
    "nav_bar": ScreenRegion("nav_bar", 0, 1840, 1080, 80),
    "top_half": ScreenRegion("top_half", 0, 0, 1080, 960),
    "bottom_half": ScreenRegion("bottom_half", 0, 960, 1080, 960),
    "center": ScreenRegion("center", 270, 480, 540, 960),
    "full": ScreenRegion("full", 0, 0, 1080, 1920),
}


class ScreenAnalyzer:
    """
    High-level screen analysis combining vision tools.

    Usage:
        analyzer = ScreenAnalyzer("R5CT1234XYZ")
        screenshot = analyzer.capture()
        result = analyzer.find_template("ok_button.png")
        text = analyzer.read_text(region=(0, 0, 500, 100))
    """

    def __init__(
        self,
        serial: str,
        template_dir: str = "templates",
    ):
        self.serial = serial
        self._client = AdbClient(serial=serial)
        self._capture = ScreenshotCapture(self._client)
        self._matcher = TemplateMatcher(template_dir=template_dir)
        self._ocr = OcrEngine()
        self._color = ColorDetector()
        self._preprocess = ImagePreprocessor()
        self._last_screenshot: Optional[np.ndarray] = None

    def capture(self) -> np.ndarray:
        """Take a fresh screenshot from the device.

        Returns:
            BGR numpy array.
        """
        img_bytes = self._capture.capture_bytes()
        nparr = np.frombuffer(img_bytes, np.uint8)
        img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
        self._last_screenshot = img
        return img

    @property
    def last_screenshot(self) -> Optional[np.ndarray]:
        """Return the last captured screenshot (or None)."""
        return self._last_screenshot

    # ── Template matching ──────────────────────────────────────

    def find_template(
        self,
        template: str,
        threshold: float = 0.85,
        screenshot: Optional[np.ndarray] = None,
        region: Optional[tuple[int, int, int, int]] = None,
    ) -> Optional[MatchResult]:
        """Find a template on the current screen.

        Args:
            template:   Template image name/path.
            threshold:  Confidence threshold.
            screenshot: Use this screenshot (None = capture new).
            region:     (x, y, w, h) to search within.

        Returns:
            MatchResult or None.
        """
        img = screenshot if screenshot is not None else self.capture()
        return self._matcher.find(template, img, threshold=threshold, region=region)

    def find_all_templates(
        self,
        template: str,
        threshold: float = 0.85,
        screenshot: Optional[np.ndarray] = None,
    ) -> list[MatchResult]:
        """Find all occurrences of a template."""
        img = screenshot if screenshot is not None else self.capture()
        return self._matcher.find_all(template, img, threshold=threshold)

    def find_any_template(
        self,
        templates: list[str],
        threshold: float = 0.85,
        screenshot: Optional[np.ndarray] = None,
    ) -> Optional[MatchResult]:
        """Find the first matching template from a list."""
        img = screenshot if screenshot is not None else self.capture()
        return self._matcher.find_any(templates, img, threshold=threshold)

    def wait_for_template(
        self,
        template: str,
        timeout: float = 30.0,
        threshold: float = 0.85,
    ) -> MatchResult:
        """Wait for a template to appear on screen."""
        return self._matcher.wait_for(
            template, self.capture,
            threshold=threshold, timeout=timeout,
        )

    # ── OCR ────────────────────────────────────────────────────

    def read_text(
        self,
        screenshot: Optional[np.ndarray] = None,
        region: Optional[tuple[int, int, int, int]] = None,
    ) -> str:
        """Read all text from the screen or a region.

        Args:
            screenshot: Use this screenshot (None = capture new).
            region:     (x, y, w, h) crop region.

        Returns:
            Extracted text.
        """
        img = screenshot if screenshot is not None else self.capture()
        return self._ocr.extract_text(img, region=region)

    def find_text(
        self,
        text: str,
        screenshot: Optional[np.ndarray] = None,
        region: Optional[tuple[int, int, int, int]] = None,
    ) -> Optional[OcrResult]:
        """Find specific text on screen."""
        img = screenshot if screenshot is not None else self.capture()
        return self._ocr.find_text(text, img, region=region)

    def wait_for_text(
        self,
        text: str,
        timeout: float = 30.0,
    ) -> OcrResult:
        """Wait for text to appear on screen."""
        return self._ocr.wait_for_text(text, self.capture, timeout=timeout)

    # ── Colour ─────────────────────────────────────────────────

    def check_pixel_color(
        self,
        x: int, y: int,
        expected_bgr: tuple[int, int, int],
        tolerance: int = 30,
        screenshot: Optional[np.ndarray] = None,
    ) -> bool:
        """Check if a pixel matches expected colour."""
        img = screenshot if screenshot is not None else self.capture()
        return self._color.pixel_matches((x, y), img, expected_bgr, tolerance)

    def find_color(
        self,
        target_bgr: tuple[int, int, int],
        tolerance: int = 30,
        screenshot: Optional[np.ndarray] = None,
        region: Optional[tuple[int, int, int, int]] = None,
    ) -> list[ColorMatch]:
        """Find regions of a specific colour."""
        img = screenshot if screenshot is not None else self.capture()
        return self._color.find_color_region(img, target_bgr, tolerance, region=region)

    # ── Preprocessing helpers ──────────────────────────────────

    def enhance(self, image: np.ndarray) -> np.ndarray:
        """Apply standard preprocessing pipeline for OCR."""
        img = self._preprocess.enhance_contrast(image)
        img = self._preprocess.sharpen(img)
        return img

    # ── Screen state detection ─────────────────────────────────

    def is_screen_changed(
        self,
        threshold: float = 0.95,
    ) -> bool:
        """Check if the screen has changed since last capture.

        Captures a new screenshot and compares to last_screenshot.

        Returns:
            True if screen content has changed.
        """
        if self._last_screenshot is None:
            self.capture()
            return True

        old = self._last_screenshot
        new = self.capture()
        return not TemplateMatcher.similar(old, new, threshold=threshold)

    def get_screen_resolution(self) -> tuple[int, int]:
        """Get the device screen resolution.

        Returns:
            (width, height).
        """
        img = self.capture()
        h, w = img.shape[:2]
        return (w, h)
