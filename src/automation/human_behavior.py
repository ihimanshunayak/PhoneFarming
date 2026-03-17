"""
PhoneFarming - Human-like Behavior (T032)

Add randomness and timing variations to simulate human interaction.
Prevents automation detection by apps.
"""

from __future__ import annotations

import logging
import random
import time
from typing import Optional

logger = logging.getLogger(__name__)


class HumanBehavior:
    """
    Add human-like randomness to automation actions.

    Usage:
        human = HumanBehavior(speed="normal")
        human.wait()                     # random short wait
        x, y = human.jitter(500, 1000)   # random offset
    """

    SPEED_PROFILES = {
        "fast": {"min_delay": 0.1, "max_delay": 0.5, "jitter": 3},
        "normal": {"min_delay": 0.3, "max_delay": 1.5, "jitter": 8},
        "slow": {"min_delay": 0.5, "max_delay": 3.0, "jitter": 15},
        "very_slow": {"min_delay": 1.0, "max_delay": 5.0, "jitter": 20},
    }

    def __init__(self, speed: str = "normal"):
        profile = self.SPEED_PROFILES.get(speed, self.SPEED_PROFILES["normal"])
        self.min_delay = profile["min_delay"]
        self.max_delay = profile["max_delay"]
        self.jitter_px = profile["jitter"]

    def wait(self, min_s: Optional[float] = None, max_s: Optional[float] = None) -> float:
        """Wait a random duration.

        Args:
            min_s: Override minimum wait.
            max_s: Override maximum wait.

        Returns:
            Actual wait duration.
        """
        lo = min_s if min_s is not None else self.min_delay
        hi = max_s if max_s is not None else self.max_delay
        delay = random.uniform(lo, hi)
        time.sleep(delay)
        return delay

    def random_wait(self, min_s: Optional[float] = None, max_s: Optional[float] = None) -> float:
        """Backward-compatible alias for wait()."""
        return self.wait(min_s=min_s, max_s=max_s)

    def jitter(self, x: int, y: int) -> tuple[int, int]:
        """Add random pixel offset to coordinates.

        Args:
            x, y: Original coordinates.

        Returns:
            (x + offset, y + offset).
        """
        dx = random.randint(-self.jitter_px, self.jitter_px)
        dy = random.randint(-self.jitter_px, self.jitter_px)
        return (x + dx, y + dy)

    def random_tap_duration(self) -> int:
        """Return a random tap duration in ms (for long-press variation)."""
        return random.randint(50, 150)

    def random_swipe_duration(self) -> int:
        """Return a random swipe duration in ms."""
        return random.randint(200, 600)

    def should_do_random_action(self, probability: float = 0.05) -> bool:
        """Randomly decide whether to perform an extra action.

        Use for occasional random scrolls, pauses, etc.

        Args:
            probability: 0-1 chance.

        Returns:
            True with given probability.
        """
        return random.random() < probability

    def random_scroll_distance(self, base: int = 500) -> int:
        """Return a randomised scroll distance.

        Args:
            base: Base distance.

        Returns:
            Distance ± 30%.
        """
        variation = int(base * 0.3)
        return base + random.randint(-variation, variation)

    def random_typing_delay(self) -> float:
        """Return a random per-character typing delay (seconds)."""
        return random.uniform(0.02, 0.15)

    def simulate_reading_pause(self, text_length: int = 50) -> float:
        """Simulate human reading time.

        Args:
            text_length: Approximate character count.

        Returns:
            Wait time in seconds.
        """
        # Average reading: ~250 WPM ≈ 20 chars/sec
        read_time = text_length / 20.0
        variance = random.uniform(0.5, 1.5)
        total = read_time * variance
        time.sleep(total)
        return total
