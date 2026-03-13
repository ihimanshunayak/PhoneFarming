"""
PhoneFarming - Image Preprocessing (T021)

Common image transformations for better template matching & OCR:
grayscale, threshold, blur, edge detection, contrast enhancement.
"""

from __future__ import annotations

import logging

import cv2
import numpy as np

logger = logging.getLogger(__name__)


class ImagePreprocessor:
    """
    Static utility methods for image preprocessing.

    Usage:
        gray = ImagePreprocessor.to_grayscale(screenshot)
        binary = ImagePreprocessor.threshold(gray)
        enhanced = ImagePreprocessor.enhance_contrast(screenshot)
    """

    @staticmethod
    def to_grayscale(image: np.ndarray) -> np.ndarray:
        """Convert BGR to grayscale."""
        if len(image.shape) == 2:
            return image
        return cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)

    @staticmethod
    def threshold(
        image: np.ndarray,
        thresh: int = 0,
        max_val: int = 255,
        method: int = cv2.THRESH_BINARY + cv2.THRESH_OTSU,
    ) -> np.ndarray:
        """Apply binary threshold.

        Defaults to Otsu's automatic threshold.
        """
        gray = ImagePreprocessor.to_grayscale(image)
        _, binary = cv2.threshold(gray, thresh, max_val, method)
        return binary

    @staticmethod
    def adaptive_threshold(
        image: np.ndarray,
        block_size: int = 11,
        c: int = 2,
    ) -> np.ndarray:
        """Apply adaptive threshold (good for uneven lighting)."""
        gray = ImagePreprocessor.to_grayscale(image)
        return cv2.adaptiveThreshold(
            gray, 255,
            cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
            cv2.THRESH_BINARY,
            block_size, c,
        )

    @staticmethod
    def blur(
        image: np.ndarray,
        kernel_size: int = 5,
    ) -> np.ndarray:
        """Apply Gaussian blur to reduce noise."""
        return cv2.GaussianBlur(image, (kernel_size, kernel_size), 0)

    @staticmethod
    def sharpen(image: np.ndarray) -> np.ndarray:
        """Apply sharpening filter."""
        kernel = np.array([
            [0, -1, 0],
            [-1, 5, -1],
            [0, -1, 0],
        ])
        return cv2.filter2D(image, -1, kernel)

    @staticmethod
    def edge_detect(
        image: np.ndarray,
        low: int = 50,
        high: int = 150,
    ) -> np.ndarray:
        """Canny edge detection."""
        gray = ImagePreprocessor.to_grayscale(image)
        return cv2.Canny(gray, low, high)

    @staticmethod
    def enhance_contrast(
        image: np.ndarray,
        clip_limit: float = 2.0,
        grid_size: tuple[int, int] = (8, 8),
    ) -> np.ndarray:
        """CLAHE contrast enhancement.

        Args:
            image:      BGR or grayscale image.
            clip_limit: Contrast limit.
            grid_size:  Grid size for adaptive histogram.

        Returns:
            Enhanced image.
        """
        clahe = cv2.createCLAHE(clipLimit=clip_limit, tileGridSize=grid_size)

        if len(image.shape) == 3:
            lab = cv2.cvtColor(image, cv2.COLOR_BGR2LAB)
            l_channel = lab[:, :, 0]
            lab[:, :, 0] = clahe.apply(l_channel)
            return cv2.cvtColor(lab, cv2.COLOR_LAB2BGR)
        else:
            return clahe.apply(image)

    @staticmethod
    def resize(
        image: np.ndarray,
        width: int = 0,
        height: int = 0,
        scale: float = 0.0,
    ) -> np.ndarray:
        """Resize image by width/height or scale factor.

        Args:
            image:  Input image.
            width:  Target width (0 = auto).
            height: Target height (0 = auto).
            scale:  Scale factor (overrides width/height if > 0).

        Returns:
            Resized image.
        """
        if scale > 0:
            return cv2.resize(
                image, None, fx=scale, fy=scale,
                interpolation=cv2.INTER_LANCZOS4,
            )

        h, w = image.shape[:2]
        if width > 0 and height > 0:
            return cv2.resize(image, (width, height), interpolation=cv2.INTER_LANCZOS4)
        elif width > 0:
            ratio = width / w
            new_h = int(h * ratio)
            return cv2.resize(image, (width, new_h), interpolation=cv2.INTER_LANCZOS4)
        elif height > 0:
            ratio = height / h
            new_w = int(w * ratio)
            return cv2.resize(image, (new_w, height), interpolation=cv2.INTER_LANCZOS4)

        return image

    @staticmethod
    def crop(
        image: np.ndarray,
        x: int, y: int, w: int, h: int,
    ) -> np.ndarray:
        """Crop image to region (x, y, w, h)."""
        return image[y:y + h, x:x + w].copy()

    @staticmethod
    def invert(image: np.ndarray) -> np.ndarray:
        """Invert image colours."""
        return cv2.bitwise_not(image)

    @staticmethod
    def denoise(
        image: np.ndarray,
        strength: int = 10,
    ) -> np.ndarray:
        """Apply non-local means denoising."""
        if len(image.shape) == 3:
            return cv2.fastNlMeansDenoisingColored(image, None, strength, strength)
        return cv2.fastNlMeansDenoising(image, None, strength)

    @staticmethod
    def morph_close(
        image: np.ndarray,
        kernel_size: int = 3,
    ) -> np.ndarray:
        """Morphological close (fill small gaps in binary images)."""
        kernel = np.ones((kernel_size, kernel_size), np.uint8)
        return cv2.morphologyEx(image, cv2.MORPH_CLOSE, kernel)

    @staticmethod
    def morph_open(
        image: np.ndarray,
        kernel_size: int = 3,
    ) -> np.ndarray:
        """Morphological open (remove small noise in binary images)."""
        kernel = np.ones((kernel_size, kernel_size), np.uint8)
        return cv2.morphologyEx(image, cv2.MORPH_OPEN, kernel)
