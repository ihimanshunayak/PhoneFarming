"""
PhoneFarming - Template Cache (T023)

In-memory LRU cache for loaded template images.
Avoids repeated disk reads for frequently used templates.

Reference: AdbAutoPlayer template_cache pattern.
"""

from __future__ import annotations

import logging
from functools import lru_cache
from pathlib import Path
from typing import Optional

import cv2
import numpy as np

from src.core.exceptions import TemplateNotFoundError

logger = logging.getLogger(__name__)

# Global template cache — maps (path, scale, grayscale) → ndarray
_cache: dict[str, np.ndarray] = {}
_MAX_CACHE_SIZE = 200


def _make_key(path: str, scale: float, grayscale: bool) -> str:
    return f"{path}|{scale}|{int(grayscale)}"


class TemplateCache:
    """
    Cache for template images.

    Usage:
        cache = TemplateCache("templates/")
        img = cache.get("ok_button.png")
        img_scaled = cache.get("ok_button.png", scale=0.8)
        cache.clear()
    """

    def __init__(self, template_dir: Optional[str | Path] = None):
        self._dir = Path(template_dir) if template_dir else Path("templates")

    def get(
        self,
        name: str | Path,
        scale: float = 1.0,
        grayscale: bool = False,
    ) -> np.ndarray:
        """Get a template image from cache (loads from disk on first access).

        Args:
            name:      Template filename (relative to template_dir).
            scale:     Scale factor (1.0 = original).
            grayscale: Return grayscale version.

        Returns:
            Loaded (and optionally transformed) image.

        Raises:
            TemplateNotFoundError: Image not found on disk.
        """
        path = self._resolve(name)
        key = _make_key(str(path), scale, grayscale)

        if key in _cache:
            return _cache[key]

        # Load from disk
        img = cv2.imdecode(
            np.fromfile(str(path), dtype=np.uint8), cv2.IMREAD_COLOR
        )
        if img is None:
            raise TemplateNotFoundError(f"Cannot load template: {path}")

        # Apply scale
        if scale != 1.0:
            new_w = int(img.shape[1] * scale)
            new_h = int(img.shape[0] * scale)
            img = cv2.resize(img, (new_w, new_h), interpolation=cv2.INTER_LANCZOS4)

        # Apply grayscale
        if grayscale:
            img = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)

        # Evict if cache is full (simple FIFO eviction)
        if len(_cache) >= _MAX_CACHE_SIZE:
            oldest_key = next(iter(_cache))
            del _cache[oldest_key]

        _cache[key] = img
        logger.debug("Cached template: %s (scale=%.2f, gray=%s)", path.name, scale, grayscale)
        return img

    def preload(
        self,
        names: list[str],
        scales: Optional[list[float]] = None,
        grayscale: bool = False,
    ) -> int:
        """Preload multiple templates into cache.

        Args:
            names:     List of template filenames.
            scales:    List of scale factors to preload for each.
            grayscale: Also preload grayscale versions.

        Returns:
            Number of templates loaded.
        """
        loaded = 0
        scale_list = scales or [1.0]

        for name in names:
            for scale in scale_list:
                try:
                    self.get(name, scale=scale, grayscale=False)
                    loaded += 1
                    if grayscale:
                        self.get(name, scale=scale, grayscale=True)
                        loaded += 1
                except TemplateNotFoundError:
                    logger.warning("Template not found for preloading: %s", name)

        logger.info("Preloaded %d template variants", loaded)
        return loaded

    def invalidate(self, name: Optional[str] = None) -> None:
        """Remove template(s) from cache.

        Args:
            name: Template name (None = clear all).
        """
        global _cache
        if name is None:
            count = len(_cache)
            _cache.clear()
            logger.info("Cleared all %d cached templates", count)
        else:
            path_str = str(self._resolve(name))
            keys_to_remove = [k for k in _cache if k.startswith(path_str + "|")]
            for k in keys_to_remove:
                del _cache[k]
            logger.debug("Invalidated %d cache entries for %s", len(keys_to_remove), name)

    def clear(self) -> None:
        """Clear the entire cache."""
        self.invalidate()

    @property
    def size(self) -> int:
        """Number of entries in cache."""
        return len(_cache)

    def _resolve(self, name: str | Path) -> Path:
        """Resolve template path."""
        path = Path(name)
        if not path.is_absolute():
            path = self._dir / path
        if not path.suffix:
            path = path.with_suffix(".png")
        return path
