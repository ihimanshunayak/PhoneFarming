# UI Automation Layer

UI automation allows automation scripts to interact with application UI elements.

## Framework Options

Appium
UIAutomator
Espresso

## Capabilities

open application
click buttons
scroll lists
input text
wait for element

## Example

find element by text

click element

wait for UI state


Options

Appium — WebDriver protocol; cross-platform; supports parallel sessions and many drivers. Good for tests and multi-device orchestration.

UiAutomator2 / Espresso — native Android drivers (fast, stable). Appium uses these drivers under the hood for Android.

Auto.js / custom APKs — scripts run on device itself (good for high-throughput operations where ADB round-trip is too slow).

When to use which

Use Appium for standardized test suites and cross-team CI.

Use UiAutomator2 for performance and stability on Android.

Use device-resident scripts (Auto.js) for low-latency repetitive actions.

Example: Appium session (Python)
from appium import webdriver
cap = {"platformName":"Android","deviceName":"emulator-5554","appPackage":"com.example"}
driver = webdriver.Remote("http://127.0.0.1:4723/wd/hub", cap)
el = driver.find_element_by_accessibility_id("Login")
el.click()

References: Appium docs & driver model.