"""
PhoneFarming - Alert Manager (T075-T076)

Detects alert conditions and sends notifications.
"""

from __future__ import annotations

import logging
import time
from dataclasses import dataclass, field
from enum import Enum
from typing import Callable, Optional

logger = logging.getLogger(__name__)


class AlertSeverity(str, Enum):
    INFO = "info"
    WARNING = "warning"
    CRITICAL = "critical"


@dataclass
class Alert:
    """An alert event."""
    alert_id: str
    severity: AlertSeverity
    title: str
    message: str
    source: str = ""
    timestamp: float = field(default_factory=time.time)
    resolved: bool = False
    resolved_at: float = 0.0


class AlertRule:
    """A rule that checks a condition and fires alerts."""

    def __init__(
        self,
        name: str,
        condition: Callable[[], bool],
        severity: AlertSeverity = AlertSeverity.WARNING,
        message: str = "",
        cooldown: float = 300.0,  # min seconds between alerts
    ):
        self.name = name
        self.condition = condition
        self.severity = severity
        self.message = message
        self.cooldown = cooldown
        self._last_fired: float = 0.0

    def check(self) -> Optional[Alert]:
        """Check the condition and return an Alert if triggered."""
        now = time.time()

        if now - self._last_fired < self.cooldown:
            return None

        try:
            if self.condition():
                self._last_fired = now
                return Alert(
                    alert_id=f"ALR-{self.name}-{int(now)}",
                    severity=self.severity,
                    title=self.name,
                    message=self.message or f"Alert triggered: {self.name}",
                    source=self.name,
                )
        except Exception as exc:
            logger.warning("Alert rule '%s' check failed: %s", self.name, exc)

        return None


class AlertManager:
    """
    Manages alert rules and notifications.

    Usage:
        mgr = AlertManager()
        mgr.add_rule(AlertRule("high_failure_rate", lambda: failure_rate > 50))
        mgr.add_callback(send_notification)
        mgr.check_all()
    """

    def __init__(self):
        self._rules: list[AlertRule] = []
        self._alerts: list[Alert] = []
        self._callbacks: list[Callable[[Alert], None]] = []
        self._max_alerts = 500

    def add_rule(self, rule: AlertRule) -> None:
        """Add an alert rule."""
        self._rules.append(rule)
        logger.debug("Added alert rule: %s", rule.name)

    def add_callback(self, callback: Callable[[Alert], None]) -> None:
        """Add a notification callback."""
        self._callbacks.append(callback)

    def check_all(self) -> list[Alert]:
        """Check all rules and fire alerts.

        Returns:
            List of newly triggered alerts.
        """
        new_alerts = []

        for rule in self._rules:
            alert = rule.check()
            if alert:
                self._alerts.append(alert)
                new_alerts.append(alert)

                logger.warning(
                    "ALERT [%s] %s: %s",
                    alert.severity.value, alert.title, alert.message,
                )

                for cb in self._callbacks:
                    try:
                        cb(alert)
                    except Exception as exc:
                        logger.error("Alert callback error: %s", exc)

        # Trim old alerts
        if len(self._alerts) > self._max_alerts:
            self._alerts = self._alerts[-self._max_alerts:]

        return new_alerts

    def resolve(self, alert_id: str) -> bool:
        """Mark an alert as resolved."""
        for alert in self._alerts:
            if alert.alert_id == alert_id and not alert.resolved:
                alert.resolved = True
                alert.resolved_at = time.time()
                logger.info("Alert resolved: %s", alert_id)
                return True
        return False

    def get_active(self) -> list[Alert]:
        """Get unresolved alerts."""
        return [a for a in self._alerts if not a.resolved]

    def get_all(self, limit: int = 50) -> list[Alert]:
        """Get recent alerts."""
        return self._alerts[-limit:]

    @property
    def active_count(self) -> int:
        return sum(1 for a in self._alerts if not a.resolved)

    # ── Built-in Rules ─────────────────────────────────────────

    @classmethod
    def create_default_rules(
        cls,
        get_queue_size: Callable[[], int],
        get_failure_count: Callable[[], int],
        get_device_count: Callable[[], int],
    ) -> list[AlertRule]:
        """Create common alert rules.

        Args:
            get_queue_size: Callable returning current queue size.
            get_failure_count: Callable returning total failure count.
            get_device_count: Callable returning online device count.
        """
        return [
            AlertRule(
                name="queue_backlog",
                condition=lambda: get_queue_size() > 50,
                severity=AlertSeverity.WARNING,
                message="Task queue has more than 50 pending tasks",
                cooldown=600,
            ),
            AlertRule(
                name="high_failure_rate",
                condition=lambda: get_failure_count() > 10,
                severity=AlertSeverity.CRITICAL,
                message="More than 10 task failures detected",
                cooldown=300,
            ),
            AlertRule(
                name="no_devices",
                condition=lambda: get_device_count() == 0,
                severity=AlertSeverity.CRITICAL,
                message="No devices connected",
                cooldown=120,
            ),
        ]
