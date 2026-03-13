"""
PhoneFarming - Color & Pixel Detection (T024)

Detect specific colours, pixels, and colour regions on screen.
Useful for status indicators, health bars, progress indicators.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Optional

import cv2
import numpy as np

logger = logging.getLogger(__name__)


@dataclass
class ColorMatch:
    """Result of a colour detection."""
    x: int
    y: int
    width: int
    height: int
    area: int            # number of matching pixels
    percentage: float    # percentage of region that matched


class ColorDetector:
    """
    Detect colours and colour regions on screenshots.

    Usage:
        detector = ColorDetector()
        # Check if pixel at (100, 200) is red
        is_red = detector.pixel_matches((100, 200), screenshot, (0, 0, 200), tolerance=40)
        # Find all green regions
        matches = detector.find_color_region(screenshot, (0, 200, 0), tolerance=50)
    """

    @staticmethod
    def get_pixel(
        image: np.ndarray,
        point: tuple[int, int],
    ) -> tuple[int, int, int]:
        """Get the BGR colour of a pixel.

        Args:
            image: BGR image.
            point: (x, y) coordinates.

        Returns:
            (B, G, R) colour tuple.
        """
        x, y = point
        b, g, r = image[y, x]
        return (int(b), int(g), int(r))

    @staticmethod
    def pixel_matches(
        point: tuple[int, int],
        image: np.ndarray,
        target_bgr: tuple[int, int, int],
        tolerance: int = 30,
    ) -> bool:
        """Check if a pixel matches a target colour.

        Args:
            point:      (x, y) coordinates.
            image:      BGR image.
            target_bgr: Target (B, G, R) colour.
            tolerance:  Acceptable per-channel difference.

        Returns:
            True if pixel matches within tolerance.
        """
        x, y = point
        pixel = image[y, x]
        return all(
            abs(int(pixel[i]) - target_bgr[i]) <= tolerance
            for i in range(3)
        )

    @staticmethod
    def find_color_region(
        image: np.ndarray,
        target_bgr: tuple[int, int, int],
        tolerance: int = 30,
        min_area: int = 100,
        region: Optional[tuple[int, int, int, int]] = None,
    ) -> list[ColorMatch]:
        """Find contiguous regions of a specific colour.

        Args:
            image:      BGR image.
            target_bgr: Target (B, G, R).
            tolerance:  Per-channel tolerance.
            min_area:   Minimum contour area to include.
            region:     (x, y, w, h) to search within.

        Returns:
            List of ColorMatch.
        """
        img = image.copy()
        offset_x, offset_y = 0, 0

        if region:
            rx, ry, rw, rh = region
            img = img[ry:ry + rh, rx:rx + rw]
            offset_x, offset_y = rx, ry

        lower = np.array([max(0, c - tolerance) for c in target_bgr], dtype=np.uint8)
        upper = np.array([min(255, c + tolerance) for c in target_bgr], dtype=np.uint8)

        mask = cv2.inRange(img, lower, upper)
        contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

        total_pixels = img.shape[0] * img.shape[1]
        results: list[ColorMatch] = []

        for cnt in contours:
            area = cv2.contourArea(cnt)
            if area < min_area:
                continue
            bx, by, bw, bh = cv2.boundingRect(cnt)
            results.append(ColorMatch(
                x=bx + offset_x,
                y=by + offset_y,
                width=bw,
                height=bh,
                area=int(area),
                percentage=round(area / total_pixels * 100, 2),
            ))

        results.sort(key=lambda m: m.area, reverse=True)
        return results

    @staticmethod
    def find_color_hsv(
        image: np.ndarray,
        lower_hsv: tuple[int, int, int],
        upper_hsv: tuple[int, int, int],
        min_area: int = 100,
    ) -> list[ColorMatch]:
        """Find colour regions using HSV colour space (more robust).

        Args:
            image:     BGR image.
            lower_hsv: Lower HSV bound (H: 0-179, S: 0-255, V: 0-255).
            upper_hsv: Upper HSV bound.
            min_area:  Minimum contour area.

        Returns:
            List of ColorMatch.
        """
        hsv = cv2.cvtColor(image, cv2.COLOR_BGR2HSV)
        lower = np.array(lower_hsv, dtype=np.uint8)
        upper = np.array(upper_hsv, dtype=np.uint8)

        mask = cv2.inRange(hsv, lower, upper)
        contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

        total_pixels = image.shape[0] * image.shape[1]
        results: list[ColorMatch] = []

        for cnt in contours:
            area = cv2.contourArea(cnt)
            if area < min_area:
                continue
            bx, by, bw, bh = cv2.boundingRect(cnt)
            results.append(ColorMatch(
                x=bx, y=by, width=bw, height=bh,
                area=int(area),
                percentage=round(area / total_pixels * 100, 2),
            ))

        results.sort(key=lambda m: m.area, reverse=True)
        return results

    @staticmethod
    def dominant_color(
        image: np.ndarray,
        k: int = 3,
    ) -> list[tuple[int, int, int]]:
        """Find the dominant colours using k-means clustering.

        Args:
            image: BGR image.
            k:     Number of colour clusters.

        Returns:
            List of (B, G, R) dominant colours sorted by frequency.
        """
        pixels = image.reshape(-1, 3).astype(np.float32)

        criteria = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 100, 0.2)
        _, labels, centers = cv2.kmeans(
            pixels, k, None, criteria, 10, cv2.KMEANS_RANDOM_CENTERS
        )

        # Count occurrences per cluster
        _, counts = np.unique(labels, return_counts=True)
        sorted_indices = np.argsort(-counts)

        return [
            (int(centers[i][0]), int(centers[i][1]), int(centers[i][2]))
            for i in sorted_indices
        ]

    @staticmethod
    def count_color_pixels(
        image: np.ndarray,
        target_bgr: tuple[int, int, int],
        tolerance: int = 30,
        region: Optional[tuple[int, int, int, int]] = None,
    ) -> int:
        """Count pixels matching a specific colour.

        Args:
            image:      BGR image.
            target_bgr: Target colour.
            tolerance:  Per-channel tolerance.
            region:     Optional (x, y, w, h) crop.

        Returns:
            Number of matching pixels.
        """
        img = image.copy()
        if region:
            rx, ry, rw, rh = region
            img = img[ry:ry + rh, rx:rx + rw]

        lower = np.array([max(0, c - tolerance) for c in target_bgr], dtype=np.uint8)
        upper = np.array([min(255, c + tolerance) for c in target_bgr], dtype=np.uint8)
        mask = cv2.inRange(img, lower, upper)
        return int(cv2.countNonZero(mask))
