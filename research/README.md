# PhoneFarming — Research Index

This folder contains external research references for designing a legitimate Android device lab / device farm for app QA, compatibility testing, UI automation, and fleet management.

## Research documents

1. [Open-source project catalogue](01-open-source-projects.md)
2. [Architecture patterns and system design](02-architecture-patterns.md)
3. [Android control and UI automation](03-android-control-and-automation.md)
4. [Screen streaming and visual testing](04-screen-streaming-and-vision.md)
5. [Queues, scheduling, and device allocation](05-queues-scheduling-and-device-allocation.md)
6. [Device discovery, health, and fleet operations](06-device-discovery-and-fleet-operations.md)
7. [Scaling, infrastructure, and observability](07-scaling-and-observability.md)
8. [Learning roadmap and implementation sequence](08-learning-roadmap.md)
9. [Licensing, security, and responsible-use checklist](09-licensing-security-and-responsible-use.md)
10. [Research methodology and validation notes](10-research-notes.md)

## Primary project references

- [PhoneFarming repository](https://github.com/ihimanshunayak/PhoneFarming)
- [Existing design documentation](../Docs/)
- [Android Debug Bridge (ADB)](https://developer.android.com/tools/adb)

## Scope

This research is for authorized Android device labs: app QA, compatibility tests, UI regression, screenshots, logs, performance observations, device health, and controlled task execution. It excludes artificial engagement, fake views/followers, ad-click manipulation, account abuse, bypassing platform safeguards, and anti-detection systems.

## Research rules

- Treat repositories as implementation references, not automatically production-ready dependencies.
- Check current activity, releases, issues, license, dependencies, and security before adoption.
- Prototype against owned test devices before choosing an architecture.
- Keep recommendations separate from the actual implementation; project design documents remain in `Docs/`.

## Project implementation stages

The project will be delivered in two stages. Both stages use the same control plane, device registry, task model, and dashboard.

11. [Stage 1 — Complete USB-connected Android device farm](STAGE-1-USB-DEVICE-FARM.md)
12. [Stage 2 — Wireless Android Agent and remote device fleet](STAGE-2-WIRELESS-ANDROID-AGENT.md)
13. [System flowcharts — overall architecture, USB, wireless, and task lifecycle](SYSTEM-FLOWCHART.md)

### Delivery sequence

- **Stage 1 first:** complete the USB-connected system, including provider hosts, ADB discovery, device registry, durable task execution, automation, dashboard, monitoring, and security.
- **Stage 2 second:** add the Android Agent for internet-connected phones that do not need a continuously attached PC. Wireless devices join the same registry, scheduler, and dashboard.
- Do not build a second task system for Stage 2. Extend the Stage 1 contracts and check each device's capabilities before dispatching work.
