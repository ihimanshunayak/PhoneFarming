"""
PhoneFarming - Template Matcher (T018 / T019)

OpenCV-based template matching with multi-scale support.
Finds UI elements on device screenshots using reference images.

Reference: AdbAutoPlayer TemplateMatcher (cv2.TM_CCOEFF_NORMED).
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from enum import Enum
from pathlib import Path
from typing import Optional

import cv2
import numpy as np

from src.core.exceptions import TemplateNotFoundError, MatchNotFoundError

logger = logging.getLogger(__name__)


class MatchMode(str, Enum):
    """Which match to return when multiple locations match."""
    BEST = "best"           # Highest confidence
    TOP_LEFT = "top_left"   # Closest to top-left corner
    TOP_RIGHT = "top_right"
    BOTTOM_LEFT = "bottom_left"
    BOTTOM_RIGHT = "bottom_right"


@dataclass(frozen=True)
class MatchResult:
    """Result of a template match."""
    x: int            # Centre x
    y: int            # Centre y
    width: int
    height: int
    confidence: float
    template_name: str = ""

    @property
    def top_left(self) -> tuple[int, int]:
        return (self.x - self.width // 2, self.y - self.height // 2)

    @property
    def center(self) -> tuple[int, int]:
        return (self.x, self.y)

    @property
    def box(self) -> tuple[int, int, int, int]:
        """(x, y, w, h) of the bounding box."""
        tl = self.top_left
        return (tl[0], tl[1], self.width, self.height)


def _to_grayscale(image: np.ndarray) -> np.ndarray:
    if len(image.shape) == 2:
        return image
    return cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)


def _validate_sizes(base: np.ndarray, template: np.ndarray) -> None:
    bh, bw = base.shape[:2]
    th, tw = template.shape[:2]
    if th > bh or tw > bw:
        raise ValueError(
            f"Template ({tw}x{th}) is larger than base image ({bw}x{bh})"
        )


class TemplateMatcher:
    """
    OpenCV template matcher.

    Usage:
        matcher = TemplateMatcher()
        result = matcher.find("templates/ok_button.png", screenshot)
        if result:
            print(result.center)
    """

    DEFAULT_THRESHOLD = 0.85

    def __init__(self, template_dir: Optional[Path] = None):
        self._template_dir = template_dir or Path("templates")

    # ── Single match ───────────────────────────────────────────

    def find(
        self,
        template: str | Path | np.ndarray,
        screenshot: np.ndarray,
        threshold: float = DEFAULT_THRESHOLD,
        grayscale: bool = True,
        match_mode: MatchMode = MatchMode.BEST,
        region: Optional[tuple[int, int, int, int]] = None,
    ) -> Optional[MatchResult]:
        """Find a single template match in the screenshot.

        Args:
            template:   Path to template image, or ndarray.
            screenshot: BGR screenshot.
            threshold:  Minimum confidence (0-1).
            grayscale:  Convert to grayscale before matching.
            match_mode: Which match to return.
            region:     (x, y, w, h) crop region before matching.

        Returns:
            MatchResult or None.
        """
        template_img, template_name = self._load_template(template)
        base = screenshot.copy()

        # Optional region crop
        offset_x, offset_y = 0, 0
        if region:
            rx, ry, rw, rh = region
            base = base[ry:ry + rh, rx:rx + rw]
            offset_x, offset_y = rx, ry

        if grayscale:
            base = _to_grayscale(base)
            template_img = _to_grayscale(template_img)

        _validate_sizes(base, template_img)

        result = cv2.matchTemplate(base, template_img, cv2.TM_CCOEFF_NORMED)
        th, tw = template_img.shape[:2]

        if match_mode == MatchMode.BEST:
            _, max_val, _, max_loc = cv2.minMaxLoc(result)
            if max_val >= threshold:
                cx = max_loc[0] + tw // 2 + offset_x
                cy = max_loc[1] + th // 2 + offset_y
                return MatchResult(
                    x=cx, y=cy, width=tw, height=th,
                    confidence=float(max_val), template_name=template_name,
                )
            return None

        # Directional match modes
        locations = np.where(result >= threshold)
        if len(locations[0]) == 0:
            return None

        matches = list(zip(locations[1], locations[0]))  # (x, y)
        sort_keys = {
            MatchMode.TOP_LEFT: lambda p: (p[1], p[0]),
            MatchMode.TOP_RIGHT: lambda p: (p[1], -p[0]),
            MatchMode.BOTTOM_LEFT: lambda p: (-p[1], p[0]),
            MatchMode.BOTTOM_RIGHT: lambda p: (-p[1], -p[0]),
        }
        selected = min(matches, key=sort_keys[match_mode])
        conf = float(result[selected[1], selected[0]])
        cx = selected[0] + tw // 2 + offset_x
        cy = selected[1] + th // 2 + offset_y

        return MatchResult(
            x=cx, y=cy, width=tw, height=th,
            confidence=conf, template_name=template_name,
        )

    # ── Find all matches ───────────────────────────────────────

    def find_all(
        self,
        template: str | Path | np.ndarray,
        screenshot: np.ndarray,
        threshold: float = DEFAULT_THRESHOLD,
        grayscale: bool = True,
        min_distance: int = 10,
        region: Optional[tuple[int, int, int, int]] = None,
    ) -> list[MatchResult]:
        """Find all occurrences of a template.

        Args:
            template:     Path to template image, or ndarray.
            screenshot:   BGR screenshot.
            threshold:    Minimum confidence.
            grayscale:    Convert to grayscale.
            min_distance: Min pixel distance between matches (NMS).
            region:       (x, y, w, h) crop before matching.

        Returns:
            List of MatchResult sorted by confidence (highest first).
        """
        template_img, template_name = self._load_template(template)
        base = screenshot.copy()

        offset_x, offset_y = 0, 0
        if region:
            rx, ry, rw, rh = region
            base = base[ry:ry + rh, rx:rx + rw]
            offset_x, offset_y = rx, ry

        if grayscale:
            base = _to_grayscale(base)
            template_img = _to_grayscale(template_img)

        _validate_sizes(base, template_img)

        result = cv2.matchTemplate(base, template_img, cv2.TM_CCOEFF_NORMED)
        th, tw = template_img.shape[:2]

        locations = np.where(result >= threshold)
        if len(locations[0]) == 0:
            return []

        points_with_scores = [
            ((int(x), int(y)), float(result[y, x]))
            for x, y in zip(locations[1], locations[0])
        ]
        points_with_scores.sort(key=lambda p: p[1], reverse=True)

        # Non-maximum suppression
        filtered = self._suppress_close_matches(
            [p for p, _ in points_with_scores], min_distance
        )

        score_lookup = {pt: sc for pt, sc in points_with_scores}
        matches = []
        for pt in filtered:
            cx = pt[0] + tw // 2 + offset_x
            cy = pt[1] + th // 2 + offset_y
            matches.append(
                MatchResult(
                    x=cx, y=cy, width=tw, height=th,
                    confidence=score_lookup[pt],
                    template_name=template_name,
                )
            )

        return matches

    # ── Multi-scale match (T019) ───────────────────────────────

    def find_multiscale(
        self,
        template: str | Path | np.ndarray,
        screenshot: np.ndarray,
        threshold: float = DEFAULT_THRESHOLD,
        scales: Optional[list[float]] = None,
        grayscale: bool = True,
    ) -> Optional[MatchResult]:
        """Find a template at multiple scales.

        Useful when devices have different resolutions.

        Args:
            template:   Template image path or ndarray.
            screenshot: BGR screenshot.
            threshold:  Min confidence.
            scales:     List of scale factors (e.g. [0.8, 1.0, 1.2]).
            grayscale:  Convert to grayscale.

        Returns:
            Best MatchResult across all scales, or None.
        """
        if scales is None:
            scales = [0.5, 0.75, 0.8, 0.9, 1.0, 1.1, 1.2, 1.5]

        template_img, template_name = self._load_template(template)
        base = screenshot.copy()

        if grayscale:
            base = _to_grayscale(base)
            template_img = _to_grayscale(template_img)

        best: Optional[MatchResult] = None

        for scale in scales:
            scaled = cv2.resize(
                template_img, None,
                fx=scale, fy=scale,
                interpolation=cv2.INTER_LANCZOS4,
            )
            sh, sw = scaled.shape[:2]
            bh, bw = base.shape[:2]

            if sh > bh or sw > bw:
                continue

            result = cv2.matchTemplate(base, scaled, cv2.TM_CCOEFF_NORMED)
            _, max_val, _, max_loc = cv2.minMaxLoc(result)

            if max_val >= threshold and (best is None or max_val > best.confidence):
                cx = max_loc[0] + sw // 2
                cy = max_loc[1] + sh // 2
                best = MatchResult(
                    x=cx, y=cy, width=sw, height=sh,
                    confidence=float(max_val),
                    template_name=f"{template_name}@{scale:.2f}",
                )

        return best

    # ── Find any template from a list ──────────────────────────

    def find_any(
        self,
        templates: list[str | Path],
        screenshot: np.ndarray,
        threshold: float = DEFAULT_THRESHOLD,
        grayscale: bool = True,
    ) -> Optional[MatchResult]:
        """Find the first matching template from a list.

        Args:
            templates:  List of template paths.
            screenshot: BGR screenshot.
            threshold:  Min confidence.
            grayscale:  Convert to grayscale.

        Returns:
            First MatchResult found, or None.
        """
        for tmpl in templates:
            result = self.find(tmpl, screenshot, threshold, grayscale)
            if result is not None:
                return result
        return None

    # ── Wait for template ──────────────────────────────────────

    def wait_for(
        self,
        template: str | Path,
        capture_fn,
        threshold: float = DEFAULT_THRESHOLD,
        timeout: float = 30.0,
        interval: float = 0.5,
        grayscale: bool = True,
    ) -> MatchResult:
        """Wait until a template appears on screen.

        Args:
            template:   Template image path.
            capture_fn: Callable that returns a BGR screenshot ndarray.
            threshold:  Min confidence.
            timeout:    Seconds to wait before raising.
            interval:   Seconds between captures.
            grayscale:  Convert to grayscale.

        Returns:
            MatchResult.

        Raises:
            MatchNotFoundError: Template not found within timeout.
        """
        import time
        deadline = time.time() + timeout
        while time.time() < deadline:
            screenshot = capture_fn()
            result = self.find(template, screenshot, threshold, grayscale)
            if result is not None:
                return result
            time.sleep(interval)

        raise MatchNotFoundError(
            f"Template '{template}' not found within {timeout}s"
        )

    # ── Image similarity ───────────────────────────────────────

    @staticmethod
    def similar(
        image_a: np.ndarray,
        image_b: np.ndarray,
        threshold: float = 0.90,
    ) -> bool:
        """Check if two images are similar using template matching.

        Args:
            image_a: First image.
            image_b: Second image.
            threshold: Similarity threshold.

        Returns:
            True if images are similar.
        """
        a_gray = _to_grayscale(image_a)
        b_gray = _to_grayscale(image_b)

        # Resize b to match a if different sizes
        if a_gray.shape != b_gray.shape:
            b_gray = cv2.resize(b_gray, (a_gray.shape[1], a_gray.shape[0]))

        result = cv2.matchTemplate(a_gray, b_gray, cv2.TM_CCOEFF_NORMED)
        return bool(np.max(result) >= threshold)

    # ── Internals ──────────────────────────────────────────────

    def _load_template(
        self, template: str | Path | np.ndarray
    ) -> tuple[np.ndarray, str]:
        """Load a template image.

        Returns:
            (image_array, template_name)
        """
        if isinstance(template, np.ndarray):
            return template, "<ndarray>"

        path = Path(template)
        if not path.is_absolute():
            path = self._template_dir / path

        if not path.suffix:
            path = path.with_suffix(".png")

        if not path.exists():
            raise TemplateNotFoundError(f"Template not found: {path}")

        img = cv2.imdecode(
            np.fromfile(str(path), dtype=np.uint8), cv2.IMREAD_COLOR
        )
        if img is None:
            raise TemplateNotFoundError(f"Failed to load template: {path}")

        return img, path.stem

    @staticmethod
    def _suppress_close_matches(
        points: list[tuple[int, int]], min_distance: int
    ) -> list[tuple[int, int]]:
        """Non-maximum suppression: remove points too close together."""
        if not points:
            return []

        kept: list[tuple[int, int]] = [points[0]]
        for pt in points[1:]:
            too_close = False
            for k in kept:
                dist = ((pt[0] - k[0]) ** 2 + (pt[1] - k[1]) ** 2) ** 0.5
                if dist < min_distance:
                    too_close = True
                    break
            if not too_close:
                kept.append(pt)
        return kept
