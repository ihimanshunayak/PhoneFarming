# 01 — Open-source Android Device Farm Projects

A catalogue of projects relevant to a legitimate Android device lab. Repository status, maintenance, default branch, and license can change; verify upstream before adopting.

## DeviceFarmer / STF
- Repository: https://github.com/DeviceFarmer/stf
- Focus: browser-based access and management of connected Android devices.
- Study: device inventory, allocation, remote screen access/control, ADB integration, and multi-user device access.
- Category: device-farm control plane / device access platform.

## GADS
- Repository: https://github.com/shamanec/GADS
- Focus: self-hosted device farm with Hub / Provider architecture.
- Reported concepts: remote access, streaming, device interaction, app installation, reservations, and Appium integration.
- Study: separating the central control plane from hosts physically connected to devices.
- License warning: project materials describe mixed licensing. Some components use AGPL-3.0 while the `hub-ui` is described as proprietary/obfuscated. Read current LICENSE, LICENSE-OVERVIEW, and proprietary-license files before copying, modifying, or redistributing anything.

## Agoda Android Farm
- Repository: https://github.com/agoda-com/android-farm
- Focus: Kubernetes-oriented deployment of an OpenSTF-style Android device farm, including physical/emulated device patterns.
- Study: Helm/Kubernetes deployment, provider nodes, emulator workloads, and infrastructure automation.
- Status warning: reported archived on 14 July 2025. Use as a historical architecture reference, not as an assumed maintained production dependency.

## Zebrunner mCloud
- Repository: https://github.com/zebrunner/mcloud
- Focus: mobile device-farm ecosystem for Android and iOS testing.
- Study: remote device access, Appium-oriented test execution, and integration with test reporting.
- Verify current license, project activity, and compatibility.

## ADB Device Farm
- Repository: https://github.com/duarteenc/adb-device-farm
- Focus: Windows-oriented Android device-management application.
- Project-described concepts: discovery, persistent reconnect, live mirroring, local device registry, and visual automation workflows.
- Study: desktop-side inventory and reconnect patterns.
- Verify implementation and license from upstream.

## Android Device Farm — Kubernetes example
- Repository: https://github.com/adamkekesi/android-device-farm
- Focus: Kubernetes-based example using a DeviceFarmer control plane, emulator pool, device leasing, health/recovery ideas, and physical-device provider scaffolding.
- Study: dynamic emulator capacity, workflow-based device leasing, and separation of orchestration from device hosts.
- Treat as an example implementation; validate completeness and maintenance.

## Awesome Phone Farm
- Repository: https://github.com/entirefeed/phone-farm
- Focus: curated catalogue of phone-farm-related tools and infrastructure.
- Study: discovery of projects across device connection, mirroring, automation, fleet management, power, networking, and monitoring.
- Distinction: this is a catalogue/guide, not a complete device-farm product. Evaluate each linked project individually.

## scrcpy
- Repository: https://github.com/Genymobile/scrcpy
- Focus: display and control Android devices over USB or TCP/IP.
- Study: operator screen mirroring and troubleshooting.
- Distinction: not a complete fleet scheduler or backend.

## Appium
- Repository: https://github.com/appium/appium
- Documentation: https://appium.io/docs/en/latest/
- Focus: cross-platform UI automation framework.
- Study: driver model, sessions, stable selectors, waits, test lifecycle, and parallel test execution.
- Distinction: Appium is not by itself a fleet manager; device reservation and worker scheduling are separate concerns.

## Android Debug Bridge (ADB)
- Official documentation: https://developer.android.com/tools/adb
- Focus: official Android command-line interface for communicating with devices and emulators.
- Study: device discovery, package management, shell commands, logs, screenshots, and input operations.

## Suggested study order
1. DeviceFarmer/STF — control-plane concepts.
2. GADS — Hub / Provider separation and reservations.
3. ADB Device Farm — inventory and reconnect concepts.
4. Appium — structured UI test automation.
5. scrcpy — operator-facing screen access.
6. Agoda Android Farm — historical Kubernetes patterns.
7. Zebrunner mCloud — test-farm ecosystem integration.

## Comparison checklist
For each project record last meaningful commit/release, open issue activity, supported Android versions/hosts, physical and emulator support, concurrency and reservations, streaming protocol/latency, ADB/Appium integration, authentication, audit logging, license, third-party dependencies, and whether it is a full product, library, deployment recipe, or catalogue.
