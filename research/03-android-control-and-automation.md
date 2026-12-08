# 03 — Android Control and UI Automation

## ADB: device transport and basic control
Official guide: https://developer.android.com/tools/adb

ADB is the standard Android developer interface for communicating with connected devices and emulators. It supports discovery, package installation, shell access, log collection, screenshots, and other device-lab operations.

Engineering requirements:
- Identify devices by ADB serial, never by list position.
- Distinguish `device`, `offline`, and `unauthorized` states.
- Apply command timeouts; capture stdout, stderr, and exit code.
- Bound parallel shell processes per host.
- Keep USB-debugging authorization under the device owner's control.
- Log host, serial, task, operator, and timestamp.

## Appium: structured UI test automation
- Repository: https://github.com/appium/appium
- Documentation: https://appium.io/docs/en/latest/

Appium provides structured automation for app testing. Study its server and driver model, Android driver setup, session capabilities/lifecycle, element lookup, explicit waits, test setup/teardown, artifact capture, and parallel execution.

Appium is not inherently a fleet manager. Device reservation and worker scheduling are separate concerns.

## scrcpy: operator screen access
- Repository: https://github.com/Genymobile/scrcpy

Useful for displaying and interactively controlling Android devices. Fleet inventory, access policy, and job scheduling must be implemented separately.

## Select by use case

| Requirement | Candidate |
|---|---|
| Device discovery and basic commands | ADB |
| Repeatable app UI regression tests | Appium |
| Human troubleshooting / screen mirror | scrcpy |
| Fleet reservations and device sharing | DeviceFarmer or equivalent |

## Reliability practices
- Prefer accessibility identifiers/resource IDs over fragile coordinates.
- Use explicit waits instead of arbitrary sleeps.
- Capture failure screenshots and relevant logs.
- Distinguish test failure from infrastructure failure.
- Reset app state only when the test plan requires it.
- Restrict destructive operations to dedicated test devices.

## References
- ADB: https://developer.android.com/tools/adb
- Appium: https://github.com/appium/appium
- Appium docs: https://appium.io/docs/en/latest/
- scrcpy: https://github.com/Genymobile/scrcpy
