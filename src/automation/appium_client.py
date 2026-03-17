"""
PhoneFarming - Appium Client (T025 / T026)

Manages Appium sessions for UI automation on Android devices.
Uses UiAutomator2 driver for native Android automation.
"""

from __future__ import annotations

import logging
import time
from typing import Optional, Any
from contextlib import contextmanager

from appium import webdriver
from appium.webdriver.webdriver import WebDriver
from appium.webdriver.common.touch_action import TouchAction
from appium.webdriver.common.appiumby import AppiumBy
from appium.webdriver.support.ui import WebDriverWait
from appium.webdriver.support.expected_conditions import (
    presence_of_element_located,
    visibility_of_element_located,
    element_to_be_clickable,
    text_to_be_present_in_element,
)

from src.core.exceptions import AutomationError

logger = logging.getLogger(__name__)


class AppiumClient:
    """
    Manages Appium sessions for Android device automation.

    Usage:
        client = AppiumClient("192.168.1.100:5555", 4723)
        client.start_session("com.example.app")
        client.tap_by_id("btn_login")
        client.end_session()
    """

    def __init__(
        self,
        device_serial: str,
        appium_host: str = "127.0.0.1",
        appium_port: int = 4723,
        timeout: float = 30.0,
    ):
        self.device_serial = device_serial
        self.appium_host = appium_host
        self.appium_port = appium_port
        self.default_timeout = timeout
        self._driver: Optional[WebDriver] = None
        self._current_app: Optional[str] = None

    # ── Session Management ─────────────────────────────────────

    def start_session(
        self,
        app_package: str = "",
        app_activity: str = "",
        no_reset: bool = True,
        full_reset: bool = False,
    ) -> WebDriver:
        """Start an Appium session.

        Args:
            app_package: Package name to launch (e.g., "com.example.app")
            app_activity: Activity to start (e.g., ".MainActivity")
            no_reset: Don't reset app state
            full_reset: Perform full reset (clean install)

        Returns:
            WebDriver instance.

        Raises:
            AutomationError: If session fails to start.
        """
        if self._driver:
            logger.warning("Session already active, ending previous session")
            self.end_session()

        capabilities = {
            "platformName": "Android",
            "deviceName": self.device_serial,
            "automationName": "UiAutomator2",
            "noReset": no_reset,
            "fullReset": full_reset,
            "newCommandTimeout": 300,
            "autoGrantPermissions": True,
        }

        if app_package:
            capabilities["appPackage"] = app_package
            self._current_app = app_package

        if app_activity:
            capabilities["appActivity"] = app_activity

        # Check if connecting via USB or network
        if ":" in self.device_serial or self.device_serial.startswith("192.168"):
            # Network device (WiFi ADB)
            capabilities["udid"] = self.device_serial
            capabilities["platformVersion"] = self._get_android_version()

        url = f"http://{self.appium_host}:{self.appium_port}/wd/hub"

        try:
            logger.info(
                "Starting Appium session for %s (app: %s)",
                self.device_serial, app_package,
            )
            self._driver = webdriver.Remote(url, desired_capabilities=capabilities)
            self._driver.implicitly_wait(5)
            logger.info("Appium session started successfully")
            return self._driver

        except Exception as exc:
            logger.error("Failed to start Appium session: %s", exc)
            raise AutomationError(f"Appium session failed: {exc}")

    def end_session(self) -> None:
        """End the Appium session."""
        if self._driver:
            try:
                self._driver.quit()
                logger.info("Appium session ended for %s", self.device_serial)
            except Exception as exc:
                logger.warning("Error ending session: %s", exc)
            finally:
                self._driver = None
                self._current_app = None

    @contextmanager
    def session(
        self,
        app_package: str = "",
        app_activity: str = "",
        no_reset: bool = True,
    ):
        """Context manager for Appium sessions.

        Usage:
            with client.session("com.example.app") as driver:
                driver.find_element(AppiumBy.ID, "btn_login").click()
        """
        self.start_session(app_package, app_activity, no_reset)
        try:
            yield self._driver
        finally:
            self.end_session()

    # ── Property Access ────────────────────────────────────────

    @property
    def driver(self) -> Optional[WebDriver]:
        """Get the current WebDriver instance."""
        return self._driver

    @property
    def is_session_active(self) -> bool:
        """Check if session is active."""
        return self._driver is not None

    # ── Element Finding ────────────────────────────────────────

    def find_element(
        self,
        by: str = AppiumBy.ID,
        value: str,
        timeout: float = 10.0,
    ) -> Optional[webdriver.WebElement]:
        """Find an element with optional wait.

        Args:
            by: Locator strategy (ID, XPATH, etc.)
            value: Element identifier
            timeout: Wait time in seconds

        Returns:
            WebElement or None if not found.
        """
        if not self._driver:
            raise AutomationError("No active Appium session")

        try:
            wait = WebDriverWait(self._driver, timeout)
            element = wait.until(presence_of_element_located((by, value)))
            return element
        except Exception:
            return None

    def find_elements(
        self,
        by: str = AppiumBy.ID,
        value: str,
    ) -> list[webdriver.WebElement]:
        """Find multiple elements."""
        if not self._driver:
            raise AutomationError("No active Appium session")

        try:
            return self._driver.find_elements(by, value)
        except Exception:
            return []

    def wait_for_element(
        self,
        by: str,
        value: str,
        timeout: float = 10.0,
        visible: bool = True,
    ) -> Optional[webdriver.WebElement]:
        """Wait for element to be present or visible.

        Args:
            by: Locator strategy
            value: Element identifier
            timeout: Max wait time
            visible: Wait for visibility (True) or just presence (False)

        Returns:
            WebElement or None if timeout.
        """
        if not self._driver:
            raise AutomationError("No active Appium session")

        condition = visibility_of_element_located if visible else presence_of_element_located

        try:
            wait = WebDriverWait(self._driver, timeout)
            return wait.until(condition((by, value)))
        except Exception:
            return None

    def wait_for_element_clickable(
        self,
        by: str,
        value: str,
        timeout: float = 10.0,
    ) -> Optional[webdriver.WebElement]:
        """Wait for element to be clickable."""
        if not self._driver:
            raise AutomationError("No active Appium session")

        try:
            wait = WebDriverWait(self._driver, timeout)
            return wait.until(element_to_be_clickable((by, value)))
        except Exception:
            return None

    # ── Element Actions ────────────────────────────────────────

    def click_element(
        self,
        by: str = AppiumBy.ID,
        value: str,
        timeout: float = 10.0,
    ) -> bool:
        """Click an element."""
        element = self.wait_for_element_clickable(by, value, timeout)
        if element:
            element.click()
            return True
        return False

    def tap_element(self, element: webdriver.WebElement) -> None:
        """Tap on an element."""
        if element:
            element.click()

    def long_press_element(
        self,
        element: webdriver.WebElement,
        duration_ms: int = 1000,
    ) -> None:
        """Long press on an element."""
        action = TouchAction(self._driver)
        action.long_press(element, duration=duration_ms).release().perform()

    def send_keys(
        self,
        by: str = AppiumBy.ID,
        value: str,
        text: str,
        clear_first: bool = True,
    ) -> bool:
        """Send text to an element."""
        element = self.find_element(by, value)
        if element:
            if clear_first:
                element.clear()
            element.send_keys(text)
            return True
        return False

    # ── Touch Actions ────────────────────────────────────────

    def tap(self, x: int, y: int) -> None:
        """Tap at coordinates."""
        action = TouchAction(self._driver)
        action.tap(x=x, y=y).perform()

    def tap_percentage(self, x_percent: float, y_percent: float) -> None:
        """Tap at percentage of screen size."""
        if not self._driver:
            raise AutomationError("No active Appium session")

        size = self._driver.get_window_size()
        x = int(size["width"] * x_percent)
        y = int(size["height"] * y_percent)
        self.tap(x, y)

    def swipe(
        self,
        start_x: int,
        start_y: int,
        end_x: int,
        end_y: int,
        duration_ms: int = 300,
    ) -> None:
        """Swipe from start to end coordinates."""
        action = TouchAction(self._driver)
        action.press(x=start_x, y=start_y)
        action.wait(duration_ms)
        action.move_to(x=end_x, y=end_y)
        action.release()
        action.perform()

    def swipe_up(self, distance_percent: float = 0.5, duration_ms: int = 300) -> None:
        """Swipe up (scroll down)."""
        if not self._driver:
            raise AutomationError("No active Appium session")

        size = self._driver.get_window_size()
        start_y = int(size["height"] * 0.8)
        end_y = int(size["height"] * (0.8 - distance_percent))
        center_x = size["width"] // 2

        self.swipe(center_x, start_y, center_x, end_y, duration_ms)

    def swipe_down(self, distance_percent: float = 0.5, duration_ms: int = 300) -> None:
        """Swipe down (scroll up)."""
        if not self._driver:
            raise AutomationError("No active Appium session")

        size = self._driver.get_window_size()
        start_y = int(size["height"] * 0.2)
        end_y = int(size["height"] * (0.2 + distance_percent))
        center_x = size["width"] // 2

        self.swipe(center_x, start_y, center_x, end_y, duration_ms)

    def swipe_left(self, distance_percent: float = 0.5, duration_ms: int = 300) -> None:
        """Swipe left."""
        if not self._driver:
            raise AutomationError("No active Appium session")

        size = self._driver.get_window_size()
        start_x = int(size["width"] * 0.8)
        end_x = int(size["width"] * (0.8 - distance_percent))
        center_y = size["height"] // 2

        self.swipe(start_x, center_y, end_x, center_y, duration_ms)

    def swipe_right(self, distance_percent: float = 0.5, duration_ms: int = 300) -> None:
        """Swipe right."""
        if not self._driver:
            raise AutomationError("No active Appium session")

        size = self._driver.get_window_size()
        start_x = int(size["width"] * 0.2)
        end_x = int(size["width"] * (0.2 + distance_percent))
        center_y = size["height"] // 2

        self.swipe(start_x, center_y, end_x, center_y, duration_ms)

    # ── App Control ───────────────────────────────────────────

    def launch_app(self, app_package: str) -> None:
        """Launch an app by package name."""
        if not self._driver:
            raise AutomationError("No active Appium session")

        self._driver.start_activity(app_package, None)
        self._current_app = app_package
        logger.info("Launched app: %s", app_package)

    def close_app(self) -> None:
        """Close the current app."""
        if self._driver and self._current_app:
            self._driver.close_app()
            logger.info("Closed app: %s", self._current_app)

    def reset_app(self) -> None:
        """Reset the app (clear data)."""
        if self._driver:
            self._driver.reset()
            logger.info("Reset app")

    def hide_keyboard(self) -> None:
        """Hide the keyboard if visible."""
        if self._driver:
            try:
                self._driver.hide_keyboard()
            except Exception:
                pass

    # ── Navigation ────────────────────────────────────────────

    def press_back(self) -> None:
        """Press back button."""
        if self._driver:
            self._driver.back()

    def press_home(self) -> None:
        """Press home button."""
        if self._driver:
            self._driver.press_keycode(3)  # KEYCODE_HOME

    # ── Screenshot ────────────────────────────────────────────

    def get_screenshot(self) -> Optional[bytes]:
        """Get screenshot as bytes."""
        if not self._driver:
            raise AutomationError("No active Appium session")

        try:
            return self._driver.get_screenshot_as_png()
        except Exception as exc:
            logger.error("Screenshot failed: %s", exc)
            return None

    # ── Page Source ───────────────────────────────────────────

    def get_page_source(self) -> str:
        """Get the current page source XML."""
        if not self._driver:
            raise AutomationError("No active Appium session")

        return self._driver.page_source

    # ── Helper Methods ────────────────────────────────────────

    def _get_android_version(self) -> str:
        """Get Android version of the device."""
        # This would typically be retrieved via ADB
        return "11.0"

    def __enter__(self) -> "AppiumClient":
        return self

    def __exit__(self, exc_type, exc_val, exc_tb) -> None:
        self.end_session()

    def __repr__(self) -> str:
        return f"AppiumClient(device={self.device_serial}, session={self.is_session_active})"
