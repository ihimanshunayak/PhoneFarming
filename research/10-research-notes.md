# 10 — Research Notes, Evidence, and Validation

## How to interpret this research

This folder is an engineering research starting point, not a certification that any listed project is secure, maintained, or suitable for production. Project capabilities and maintenance status can change.

## Source classification

| Source | What it is | How to use it |
|---|---|---|
| Android ADB docs | Official platform documentation | Source of truth for ADB behavior |
| Appium docs/repo | Automation framework | Reference for test automation |
| scrcpy repo | Screen access/control utility | Reference for operator streaming |
| DeviceFarmer/STF | Device-farm project | Reference for device access and fleet model |
| GADS | Self-hosted device-farm project | Reference for Hub/Provider and reservations; verify mixed license |
| Agoda Android Farm | Kubernetes deployment example | Historical reference; reported archived July 2025 |
| Zebrunner mCloud | Mobile device-farm ecosystem | Reference for Appium/testing ecosystem |
| ADB Device Farm | Desktop device management project | Reference for discovery/reconnect UI |
| Awesome Phone Farm | Curated link catalogue | Discovery index, not a complete product |

## Validation checklist before adopting any source
- Confirm the canonical repository URL and owner.
- Check default branch, latest release, and last meaningful commit.
- Inspect open/closed issues and pull requests.
- Read license and third-party notices.
- Check supported OS, Android versions, and host requirements.
- Run a small isolated proof-of-concept.
- Review security model and exposed network services.
- Record the exact commit/tag used in your technical decision.

## External articles and guides

- Android device farm tooling overview (ADB, STF, scrcpy, device-farm layers): https://adbhandbook.com/blog/best-open-source-android-device-farm-tools
- Android CI with Kubernetes (architecture discussion): https://medium.com/@Malinskiy/android-ci-with-kubernetes-684713a83eec

These articles are secondary sources. Verify technical claims against upstream documentation and source code.

## Research refresh

When this document is revisited, update:
- Date checked.
- Repository commit/tag.
- Maintenance status.
- License summary and source path.
- Findings from a local proof-of-concept.
- Decision: adopt, prototype further, monitor, or reject.

## Evidence limitations

The project links above were identified as relevant references, but every upstream code path has not been audited line-by-line in this document. Treat capability descriptions as a guide for what to inspect, not as a substitute for a fresh code and license review.
