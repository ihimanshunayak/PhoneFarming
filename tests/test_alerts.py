"""
Tests for src.monitoring.alerts — AlertManager, AlertRule, AlertSeverity.
"""

import time
import pytest
from src.monitoring.alerts import (
    AlertSeverity,
    Alert,
    AlertRule,
    AlertManager,
)


class TestAlertSeverity:
    """Severity enum."""

    def test_three_levels(self):
        assert len(AlertSeverity) == 3

    def test_values(self):
        assert AlertSeverity.INFO.value == "info"
        assert AlertSeverity.WARNING.value == "warning"
        assert AlertSeverity.CRITICAL.value == "critical"


class TestAlert:
    """Alert data class."""

    def test_alert_creation(self):
        a = Alert(
            alert_id="ALR-001",
            severity=AlertSeverity.WARNING,
            title="Test Alert",
            message="Something happened",
        )
        assert a.alert_id == "ALR-001"
        assert a.resolved is False
        assert a.timestamp > 0


class TestAlertRule:
    """AlertRule check logic."""

    def test_fires_when_condition_true(self):
        rule = AlertRule(
            name="test_rule",
            condition=lambda: True,
            severity=AlertSeverity.WARNING,
            message="Triggered!",
            cooldown=0,  # no cooldown for testing
        )
        alert = rule.check()
        assert alert is not None
        assert alert.title == "test_rule"
        assert alert.severity == AlertSeverity.WARNING

    def test_does_not_fire_when_false(self):
        rule = AlertRule(
            name="ok_rule",
            condition=lambda: False,
            cooldown=0,
        )
        assert rule.check() is None

    def test_cooldown_prevents_repeat(self):
        rule = AlertRule(
            name="cooldown_rule",
            condition=lambda: True,
            cooldown=60,  # 60 second cooldown
        )
        first = rule.check()
        assert first is not None
        # Immediately check again — should be blocked
        second = rule.check()
        assert second is None

    def test_condition_exception_handled(self):
        rule = AlertRule(
            name="bad_rule",
            condition=lambda: 1 / 0,  # ZeroDivisionError
            cooldown=0,
        )
        # Should not raise, returns None
        assert rule.check() is None


class TestAlertManager:
    """AlertManager orchestration."""

    def test_add_rule(self, alert_manager):
        rule = AlertRule("r1", condition=lambda: False, cooldown=0)
        alert_manager.add_rule(rule)
        assert len(alert_manager._rules) == 1

    def test_check_all_fires_alerts(self, alert_manager):
        alert_manager.add_rule(
            AlertRule("fire_me", condition=lambda: True, cooldown=0)
        )
        new_alerts = alert_manager.check_all()
        assert len(new_alerts) == 1
        assert new_alerts[0].title == "fire_me"

    def test_check_all_no_alerts(self, alert_manager):
        alert_manager.add_rule(
            AlertRule("quiet", condition=lambda: False, cooldown=0)
        )
        assert alert_manager.check_all() == []

    def test_callback_invoked(self, alert_manager):
        received = []
        alert_manager.add_callback(lambda a: received.append(a))
        alert_manager.add_rule(
            AlertRule("cb_test", condition=lambda: True, cooldown=0)
        )
        alert_manager.check_all()
        assert len(received) == 1
        assert received[0].title == "cb_test"

    def test_callback_error_does_not_crash(self, alert_manager):
        def bad_callback(a):
            raise RuntimeError("boom")

        alert_manager.add_callback(bad_callback)
        alert_manager.add_rule(
            AlertRule("safe", condition=lambda: True, cooldown=0)
        )
        # Should not raise
        alerts = alert_manager.check_all()
        assert len(alerts) == 1

    def test_resolve_alert(self, alert_manager):
        alert_manager.add_rule(
            AlertRule("to_resolve", condition=lambda: True, cooldown=0)
        )
        alerts = alert_manager.check_all()
        alert_id = alerts[0].alert_id

        assert alert_manager.resolve(alert_id) is True
        assert alert_manager.active_count == 0

    def test_resolve_unknown_returns_false(self, alert_manager):
        assert alert_manager.resolve("ALR-nonexistent") is False

    def test_get_active(self, alert_manager):
        alert_manager.add_rule(
            AlertRule("active_test", condition=lambda: True, cooldown=0)
        )
        alert_manager.check_all()
        active = alert_manager.get_active()
        assert len(active) == 1

    def test_get_all(self, alert_manager):
        alert_manager.add_rule(
            AlertRule("all_test", condition=lambda: True, cooldown=0)
        )
        alert_manager.check_all()
        all_alerts = alert_manager.get_all()
        assert len(all_alerts) == 1

    def test_active_count(self, alert_manager):
        assert alert_manager.active_count == 0
        alert_manager.add_rule(
            AlertRule("count_test", condition=lambda: True, cooldown=0)
        )
        alert_manager.check_all()
        assert alert_manager.active_count == 1


class TestDefaultRules:
    """AlertManager.create_default_rules()."""

    def test_creates_three_rules(self):
        rules = AlertManager.create_default_rules(
            get_queue_size=lambda: 0,
            get_failure_count=lambda: 0,
            get_device_count=lambda: 5,
        )
        assert len(rules) == 3

    def test_queue_backlog_rule_fires(self):
        rules = AlertManager.create_default_rules(
            get_queue_size=lambda: 100,
            get_failure_count=lambda: 0,
            get_device_count=lambda: 5,
        )
        backlog_rule = next(r for r in rules if r.name == "queue_backlog")
        alert = backlog_rule.check()
        assert alert is not None
        assert alert.severity == AlertSeverity.WARNING

    def test_no_devices_rule_fires(self):
        rules = AlertManager.create_default_rules(
            get_queue_size=lambda: 0,
            get_failure_count=lambda: 0,
            get_device_count=lambda: 0,
        )
        no_dev = next(r for r in rules if r.name == "no_devices")
        alert = no_dev.check()
        assert alert is not None
        assert alert.severity == AlertSeverity.CRITICAL
