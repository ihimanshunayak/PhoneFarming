"""
PhoneFarming - OCR Engine (T020)

Tesseract-based OCR for reading text from device screenshots.
Supports word-level, line-level, and block-level detection.

Reference: AdbAutoPlayer TesseractBackend pattern.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

import cv2
import numpy as np

try:
    import pytesseract
except ImportError:
    pytesseract = None  # type: ignore

from src.core.exceptions import OcrError

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class OcrResult:
    """Single OCR detection result."""
    text: str
    confidence: float   # 0-100
    x: int              # top-left x
    y: int              # top-left y
    width: int
    height: int

    @property
    def center(self) -> tuple[int, int]:
        return (self.x + self.width // 2, self.y + self.height // 2)

    @property
    def box(self) -> tuple[int, int, int, int]:
        return (self.x, self.y, self.width, self.height)


class OcrEngine:
    """
    Tesseract OCR wrapper for screen text recognition.

    Usage:
        ocr = OcrEngine()
        text = ocr.extract_text(screenshot)
        results = ocr.detect_words(screenshot, min_confidence=60)
    """

    def __init__(
        self,
        tesseract_cmd: Optional[str] = None,
        lang: str = "eng",
        psm: int = 3,
        oem: int = 3,
    ):
        """
        Args:
            tesseract_cmd: Path to tesseract executable (auto-detect if None).
            lang:          Language code (default "eng").
            psm:           Page segmentation mode.
            oem:           OCR engine mode.
        """
        if pytesseract is None:
            raise OcrError("pytesseract not installed: pip install pytesseract")

        if tesseract_cmd:
            pytesseract.pytesseract.tesseract_cmd = tesseract_cmd

        self.lang = lang
        self.psm = psm
        self.oem = oem

    @property
    def _config(self) -> str:
        return f"--oem {self.oem} --psm {self.psm}"

    # ── Full-text extraction ───────────────────────────────────

    def extract_text(
        self,
        image: np.ndarray,
        region: Optional[tuple[int, int, int, int]] = None,
        preprocess: bool = True,
    ) -> str:
        """Extract all text from an image as a single string.

        Args:
            image:      BGR or grayscale image.
            region:     (x, y, w, h) to crop before OCR.
            preprocess: Apply grayscale + threshold preprocessing.

        Returns:
            Extracted text string.
        """
        img = self._prepare(image, region, preprocess)
        try:
            text = pytesseract.image_to_string(
                img, config=self._config, lang=self.lang
            )
            return text.strip()
        except Exception as exc:
            raise OcrError(f"OCR extraction failed: {exc}") from exc

    # ── Word-level detection ───────────────────────────────────

    def detect_words(
        self,
        image: np.ndarray,
        min_confidence: float = 50.0,
        region: Optional[tuple[int, int, int, int]] = None,
        preprocess: bool = True,
    ) -> list[OcrResult]:
        """Detect individual words with bounding boxes.

        Args:
            image:          BGR or grayscale image.
            min_confidence: Minimum confidence (0-100).
            region:         (x, y, w, h) crop.
            preprocess:     Apply preprocessing.

        Returns:
            List of OcrResult with word-level detections.
        """
        return self._detect(image, min_confidence, region, preprocess, level="word")

    # ── Line-level detection ───────────────────────────────────

    def detect_lines(
        self,
        image: np.ndarray,
        min_confidence: float = 50.0,
        region: Optional[tuple[int, int, int, int]] = None,
        preprocess: bool = True,
    ) -> list[OcrResult]:
        """Detect text lines with bounding boxes.

        Args:
            image:          BGR or grayscale image.
            min_confidence: Minimum confidence.
            region:         (x, y, w, h) crop.
            preprocess:     Apply preprocessing.

        Returns:
            List of OcrResult with line-level detections.
        """
        return self._detect(image, min_confidence, region, preprocess, level="line")

    # ── Block-level detection ──────────────────────────────────

    def detect_blocks(
        self,
        image: np.ndarray,
        min_confidence: float = 50.0,
        region: Optional[tuple[int, int, int, int]] = None,
        preprocess: bool = True,
    ) -> list[OcrResult]:
        """Detect text blocks with bounding boxes.

        Args:
            image:          BGR or grayscale image.
            min_confidence: Minimum confidence.
            region:         (x, y, w, h) crop.
            preprocess:     Apply preprocessing.

        Returns:
            List of OcrResult with block-level detections.
        """
        return self._detect(image, min_confidence, region, preprocess, level="block")

    # ── Find specific text ─────────────────────────────────────

    def find_text(
        self,
        text: str,
        image: np.ndarray,
        min_confidence: float = 50.0,
        case_sensitive: bool = False,
        region: Optional[tuple[int, int, int, int]] = None,
    ) -> Optional[OcrResult]:
        """Find a specific text string on screen.

        Args:
            text:           Text to search for.
            image:          BGR screenshot.
            min_confidence: Min confidence.
            case_sensitive: Case-sensitive matching.
            region:         (x, y, w, h) crop region.

        Returns:
            OcrResult if found, None otherwise.
        """
        words = self.detect_words(image, min_confidence, region)

        search = text if case_sensitive else text.lower()

        # Try exact word match first
        for word in words:
            compare = word.text if case_sensitive else word.text.lower()
            if compare == search:
                return word

        # Try contains match across concatenated line text
        lines = self.detect_lines(image, min_confidence, region)
        for line in lines:
            compare = line.text if case_sensitive else line.text.lower()
            if search in compare:
                return line

        return None

    # ── Wait for text ──────────────────────────────────────────

    def wait_for_text(
        self,
        text: str,
        capture_fn,
        timeout: float = 30.0,
        interval: float = 1.0,
        min_confidence: float = 50.0,
    ) -> OcrResult:
        """Wait until specific text appears on screen.

        Args:
            text:           Text to find.
            capture_fn:     Callable returning BGR screenshot.
            timeout:        Seconds to wait.
            interval:       Seconds between captures.
            min_confidence: Min confidence.

        Returns:
            OcrResult.

        Raises:
            OcrError: Text not found within timeout.
        """
        import time
        deadline = time.time() + timeout
        while time.time() < deadline:
            screenshot = capture_fn()
            result = self.find_text(text, screenshot, min_confidence)
            if result is not None:
                return result
            time.sleep(interval)

        raise OcrError(f"Text '{text}' not found within {timeout}s")

    # ── Internals ──────────────────────────────────────────────

    def _detect(
        self,
        image: np.ndarray,
        min_confidence: float,
        region: Optional[tuple[int, int, int, int]],
        preprocess: bool,
        level: str,
    ) -> list[OcrResult]:
        """Internal detection at word/line/block level."""
        img = self._prepare(image, region, preprocess)

        offset_x, offset_y = 0, 0
        if region:
            offset_x, offset_y = region[0], region[1]

        try:
            data = pytesseract.image_to_data(
                img, config=self._config, lang=self.lang,
                output_type=pytesseract.Output.DICT,
            )
        except Exception as exc:
            raise OcrError(f"OCR detection failed: {exc}") from exc

        if level == "word":
            return self._parse_words(data, min_confidence, offset_x, offset_y)
        elif level == "line":
            return self._parse_grouped(data, min_confidence, offset_x, offset_y, group_level="line")
        else:
            return self._parse_grouped(data, min_confidence, offset_x, offset_y, group_level="block")

    def _parse_words(
        self,
        data: dict,
        min_confidence: float,
        offset_x: int,
        offset_y: int,
    ) -> list[OcrResult]:
        """Parse word-level results from pytesseract data."""
        results = []
        n = len(data["text"])
        for i in range(n):
            text = data["text"][i].strip()
            conf = float(data["conf"][i])
            if not text or conf < min_confidence:
                continue
            results.append(OcrResult(
                text=text,
                confidence=conf,
                x=int(data["left"][i]) + offset_x,
                y=int(data["top"][i]) + offset_y,
                width=int(data["width"][i]),
                height=int(data["height"][i]),
            ))
        return results

    def _parse_grouped(
        self,
        data: dict,
        min_confidence: float,
        offset_x: int,
        offset_y: int,
        group_level: str,
    ) -> list[OcrResult]:
        """Parse grouped results (line or block level)."""
        groups: dict[tuple, dict] = {}
        n = len(data["text"])

        for i in range(n):
            text = data["text"][i].strip()
            conf = float(data["conf"][i])
            if not text or conf < min_confidence:
                continue

            if group_level == "line":
                key = (data["page_num"][i], data["block_num"][i],
                       data["par_num"][i], data["line_num"][i])
            else:
                key = (data["page_num"][i], data["block_num"][i])

            if key not in groups:
                groups[key] = {
                    "texts": [], "confs": [],
                    "lefts": [], "tops": [], "rights": [], "bottoms": [],
                }

            g = groups[key]
            g["texts"].append(text)
            g["confs"].append(conf)
            left = int(data["left"][i])
            top = int(data["top"][i])
            w = int(data["width"][i])
            h = int(data["height"][i])
            g["lefts"].append(left)
            g["tops"].append(top)
            g["rights"].append(left + w)
            g["bottoms"].append(top + h)

        results = []
        for g in groups.values():
            if not g["texts"]:
                continue
            combined = " ".join(g["texts"])
            avg_conf = sum(g["confs"]) / len(g["confs"])
            min_x = min(g["lefts"])
            min_y = min(g["tops"])
            max_x = max(g["rights"])
            max_y = max(g["bottoms"])
            results.append(OcrResult(
                text=combined,
                confidence=avg_conf,
                x=min_x + offset_x,
                y=min_y + offset_y,
                width=max_x - min_x,
                height=max_y - min_y,
            ))

        return results

    def _prepare(
        self,
        image: np.ndarray,
        region: Optional[tuple[int, int, int, int]],
        preprocess: bool,
    ) -> np.ndarray:
        """Prepare image for OCR."""
        img = image.copy()

        if region:
            rx, ry, rw, rh = region
            img = img[ry:ry + rh, rx:rx + rw]

        if preprocess:
            if len(img.shape) == 3:
                img = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
            img = cv2.threshold(img, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)[1]

        return img
