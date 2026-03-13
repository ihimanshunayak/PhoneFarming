"""
Tests for src.automation.human_behavior — HumanBehavior.
"""

import pytest
from unittest.mock import patch
from src.automation.human_behavior import HumanBehavior


class TestSpeedProfiles:
    """Profile configuration."""

    def test_all_profiles_exist(self):
        for speed in ("fast", "normal", "slow", "very_slow"):
            hb = HumanBehavior(speed=speed)
            assert hb.min_delay > 0
            assert hb.max_delay > hb.min_delay

    def test_default_is_normal(self):
        hb = HumanBehavior()
        normal = HumanBehavior.SPEED_PROFILES["normal"]
        assert hb.min_delay == normal["min_delay"]
        assert hb.max_delay == normal["max_delay"]

    def test_unknown_speed_falls_back_to_normal(self):
        hb = HumanBehavior(speed="nonexistent")
        normal = HumanBehavior.SPEED_PROFILES["normal"]
        assert hb.min_delay == normal["min_delay"]

    def test_fast_is_faster_than_slow(self):
        fast = HumanBehavior(speed="fast")
        slow = HumanBehavior(speed="slow")
        assert fast.min_delay < slow.min_delay
        assert fast.max_delay < slow.max_delay


class TestJitter:
    """Coordinate jitter."""

    def test_jitter_returns_tuple(self):
        hb = HumanBehavior()
        result = hb.jitter(500, 1000)
        assert isinstance(result, tuple)
        assert len(result) == 2

    def test_jitter_within_range(self):
        hb = HumanBehavior(speed="normal")
        jitter_px = hb.jitter_px
        for _ in range(100):
            x, y = hb.jitter(500, 1000)
            assert 500 - jitter_px <= x <= 500 + jitter_px
            assert 1000 - jitter_px <= y <= 1000 + jitter_px

    def test_jitter_varies(self):
        hb = HumanBehavior()
        results = {hb.jitter(500, 500) for _ in range(50)}
        # Should produce multiple distinct results
        assert len(results) > 1


class TestWait:
    """Wait with time.sleep patched to avoid slowness."""

    @patch("src.automation.human_behavior.time.sleep")
    def test_wait_default_range(self, mock_sleep):
        hb = HumanBehavior(speed="normal")
        duration = hb.wait()
        assert hb.min_delay <= duration <= hb.max_delay
        mock_sleep.assert_called_once()

    @patch("src.automation.human_behavior.time.sleep")
    def test_wait_custom_range(self, mock_sleep):
        hb = HumanBehavior()
        duration = hb.wait(min_s=0.5, max_s=1.0)
        assert 0.5 <= duration <= 1.0

    @patch("src.automation.human_behavior.time.sleep")
    def test_wait_override_min_only(self, mock_sleep):
        hb = HumanBehavior(speed="normal")
        duration = hb.wait(min_s=0.01)
        assert duration >= 0.01


class TestRandomTapDuration:
    """Random tap duration."""

    def test_returns_int_ms(self):
        hb = HumanBehavior()
        dur = hb.random_tap_duration()
        assert isinstance(dur, int)
        assert 50 <= dur <= 150


class TestRandomSwipeDuration:
    """Random swipe duration."""

    def test_returns_int_ms(self):
        hb = HumanBehavior()
        dur = hb.random_swipe_duration()
        assert isinstance(dur, int)
        assert 200 <= dur <= 600


class TestShouldDoRandomAction:
    """Probability-based random action."""

    def test_always_true_at_probability_1(self):
        hb = HumanBehavior()
        results = [hb.should_do_random_action(probability=1.0) for _ in range(10)]
        assert all(results)

    def test_always_false_at_probability_0(self):
        hb = HumanBehavior()
        results = [hb.should_do_random_action(probability=0.0) for _ in range(10)]
        assert not any(results)


class TestRandomScrollDistance:
    """Randomized scroll distance."""

    def test_within_30_percent_of_base(self):
        hb = HumanBehavior()
        base = 500
        for _ in range(50):
            dist = hb.random_scroll_distance(base)
            assert base * 0.7 <= dist <= base * 1.3


class TestRandomTypingDelay:
    """Typing delay."""

    def test_returns_positive_float(self):
        hb = HumanBehavior()
        delay = hb.random_typing_delay()
        assert isinstance(delay, float)
        assert 0.02 <= delay <= 0.15


class TestSimulateReadingPause:
    """Reading pause based on text length."""

    @patch("src.automation.human_behavior.time.sleep")
    def test_returns_positive_duration(self, mock_sleep):
        hb = HumanBehavior()
        duration = hb.simulate_reading_pause(100)
        assert duration > 0
        mock_sleep.assert_called_once()
