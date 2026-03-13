"""
PhoneFarming - Navigation & App Flow (T027 / T028)

App lifecycle management: launch, navigate, handle popups,
wait for screens, manage app state transitions.
"""

from __future__ import annotations

import logging
import time
from typing import Optional

from src.adb.adb_client import AdbClient
from src.adb.app_manager import AppManager
from src.adb.input_controller import InputController
from src.automation.ui_actions import UIActions
from src.vision.screen_analyzer import ScreenAnalyzer

logger = logging.getLogger(__name__)


class AppNavigator:
    """
    Manage app lifecycle and screen navigation.

    Usage:
        nav = AppNavigator("R5CT1234XYZ")
        nav.launch_app("com.example.app")
        nav.wait_for_screen("home_screen_indicator.png")
        nav.dismiss_popups(["popup_close.png", "dialog_ok.png"])
    """

    def __init__(
        self,
        serial: str,
        template_dir: str = "templates",
    ):
        self.serial = serial
        self._client = AdbClient(serial=serial)
        self._app_mgr = AppManager(self._client)
        self._input = InputController(self._client)
        self._ui = UIActions(serial, template_dir=template_dir)
        self._analyzer = ScreenAnalyzer(serial, template_dir=template_dir)

    # ── App lifecycle ──────────────────────────────────────────

    def launch_app(
        self,
        package: str,
        activity: Optional[str] = None,
        wait_template: Optional[str] = None,
        wait_timeout: float = 30.0,
    ) -> None:
        """Launch an app and optionally wait for a screen.

        Args:
            package:       Package name.
            activity:      Specific activity (None = default launcher).
            wait_template: Template to wait for after launch.
            wait_timeout:  Seconds to wait for template.
        """
        if activity:
            self._app_mgr.launch_activity(package, activity)
        else:
            self._app_mgr.launch(package)

        logger.info("Launched %s", package)

        if wait_template:
            self._analyzer.wait_for_template(wait_template, timeout=wait_timeout)
            logger.info("App ready: found %s", wait_template)

    def close_app(self, package: str) -> None:
        """Force stop an app."""
        self._app_mgr.force_stop(package)
        logger.info("Closed %s", package)

    def restart_app(
        self,
        package: str,
        activity: Optional[str] = None,
        delay: float = 2.0,
        wait_template: Optional[str] = None,
    ) -> None:
        """Close and relaunch an app.

        Args:
            package:       Package name.
            activity:      Specific activity.
            delay:         Seconds between close and launch.
            wait_template: Template to wait for after launch.
        """
        self.close_app(package)
        time.sleep(delay)
        self.launch_app(package, activity, wait_template)

    def clear_and_launch(
        self,
        package: str,
        activity: Optional[str] = None,
    ) -> None:
        """Clear app data then launch fresh."""
        self._app_mgr.clear_data(package)
        time.sleep(1)
        self.launch_app(package, activity)

    def is_app_running(self, package: str) -> bool:
        """Check if an app is currently in foreground."""
        current = self._app_mgr.get_current_app()
        return current is not None and package in current

    # ── Screen navigation ──────────────────────────────────────

    def wait_for_screen(
        self,
        template: str,
        timeout: float = 30.0,
        threshold: float = 0.85,
    ) -> None:
        """Wait until a specific screen/UI state is visible.

        Args:
            template:  Template that identifies the screen.
            timeout:   Seconds to wait.
            threshold: Match confidence.

        Raises:
            MatchNotFoundError: Screen not found within timeout.
        """
        self._analyzer.wait_for_template(template, timeout=timeout, threshold=threshold)
        logger.info("Screen detected: %s", template)

    def navigate_to(
        self,
        steps: list[dict],
        delay_between: float = 1.0,
    ) -> None:
        """Execute a sequence of navigation steps.

        Each step is a dict with:
          - "action": "tap_template" | "tap_text" | "tap" | "back" | "wait"
          - Additional keys depend on action.

        Example:
            [
                {"action": "tap_template", "template": "menu_button.png"},
                {"action": "wait", "template": "menu_screen.png", "timeout": 10},
                {"action": "tap_text", "text": "Settings"},
            ]
        """
        for i, step in enumerate(steps):
            action = step.get("action", "")
            logger.info("Nav step %d/%d: %s", i + 1, len(steps), action)

            if action == "tap_template":
                self._ui.tap_template(
                    step["template"],
                    threshold=step.get("threshold", 0.85),
                    timeout=step.get("timeout", 10),
                )
            elif action == "tap_text":
                self._ui.tap_text(step["text"], timeout=step.get("timeout", 10))
            elif action == "tap":
                self._ui.tap(step["x"], step["y"])
            elif action == "back":
                self._ui.press_back()
            elif action == "home":
                self._ui.press_home()
            elif action == "wait":
                self.wait_for_screen(
                    step["template"],
                    timeout=step.get("timeout", 30),
                )
            elif action == "scroll_down":
                self._ui.scroll_down(distance=step.get("distance", 500))
            elif action == "type":
                self._ui.type_text(step["text"], clear_first=step.get("clear", False))
            elif action == "sleep":
                time.sleep(step.get("duration", 1.0))
            else:
                logger.warning("Unknown navigation action: %s", action)

            time.sleep(delay_between)

    # ── Popup handling ─────────────────────────────────────────

    def dismiss_popups(
        self,
        popup_templates: list[str],
        max_attempts: int = 5,
        threshold: float = 0.80,
        delay: float = 1.0,
    ) -> int:
        """Dismiss popups by tapping matching templates.

        Args:
            popup_templates: List of close/OK button templates.
            max_attempts:    Max dismissal attempts.
            threshold:       Match confidence.
            delay:           Delay between attempts.

        Returns:
            Number of popups dismissed.
        """
        dismissed = 0
        for _ in range(max_attempts):
            screenshot = self._analyzer.capture()
            found = False

            for tmpl in popup_templates:
                result = self._analyzer.find_template(
                    tmpl, threshold=threshold, screenshot=screenshot
                )
                if result:
                    self._ui.tap(*result.center)
                    dismissed += 1
                    found = True
                    logger.info("Dismissed popup: %s", tmpl)
                    time.sleep(delay)
                    break

            if not found:
                break

        if dismissed > 0:
            logger.info("Dismissed %d popup(s)", dismissed)
        return dismissed

    def handle_dialog(
        self,
        accept_template: Optional[str] = None,
        reject_template: Optional[str] = None,
        accept: bool = True,
    ) -> bool:
        """Handle a dialog (accept or reject).

        Args:
            accept_template: Template for accept button.
            reject_template: Template for reject button.
            accept:          True to accept, False to reject.

        Returns:
            True if dialog was handled.
        """
        template = accept_template if accept else reject_template
        if not template:
            return False

        screenshot = self._analyzer.capture()
        result = self._analyzer.find_template(template, screenshot=screenshot)
        if result:
            self._ui.tap(*result.center)
            return True
        return False
