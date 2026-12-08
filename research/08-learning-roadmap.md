# 08 — Learning Roadmap and Implementation Sequence

This roadmap is for building an authorized Android QA/device-lab platform. Complete each stage with a working demonstration and tests before moving to the next.

## Stage 1 — Android device fundamentals
Study ADB, USB debugging authorization, device serials, Android package management, logcat, screenshots, and common connection states.
- Guide: https://developer.android.com/tools/adb
- Deliverable: reliable inventory of connected, offline, and unauthorized test devices.

## Stage 2 — Device registry and health
Build stable internal device IDs, metadata collection, state transitions, reconnect backoff, health checks, and quarantine.
- Reference: https://github.com/duarteenc/adb-device-farm
- Deliverable: device registry with auditable state history.

## Stage 3 — App UI testing
Learn Appium sessions, Android driver configuration, selectors, explicit waits, test lifecycle, and artifacts.
- Docs: https://appium.io/docs/en/latest/
- Deliverable: repeatable smoke test on one physical device and one emulator.

## Stage 4 — Operator screen access
Evaluate scrcpy and device-farm UIs for troubleshooting and controlled access.
- Reference: https://github.com/Genymobile/scrcpy
- Deliverable: authenticated operator view with session isolation.

## Stage 5 — Task queue and scheduler
Define task schema, lifecycle, exclusive device leases, heartbeat, cancellation, timeout, retries, and audit trail.
- Reference: https://docs.celeryq.dev/en/stable/
- Deliverable: a task is claimed once, assigned to an eligible device, and produces a result record.

## Stage 6 — Central control plane and providers
Separate API/scheduler from provider processes that are attached to the physical devices.
- References: https://github.com/DeviceFarmer/stf and https://github.com/shamanec/GADS
- Deliverable: multiple provider hosts report inventory to one control plane.

## Stage 7 — Monitoring and scale tests
Measure throughput and resource usage; add Prometheus/Grafana monitoring, quotas, backups, and incident runbooks.
- Docs: https://prometheus.io/docs/ and https://grafana.com/docs/
- Deliverable: measured capacity report with explicit limits and recovery tests.

## Learning rule
Prefer source-code reading plus small experiments over copying a large architecture wholesale. Record the repository commit/tag used, test environment, result, and unresolved questions for every experiment.
