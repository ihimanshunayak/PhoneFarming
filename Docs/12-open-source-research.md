# Open Source Research: Android Device Farm & Mobile Automation

This document lists real open-source projects and frameworks that can be used
to build a scalable Android device automation infrastructure.

These projects demonstrate architectures for:

- device farm orchestration
- remote device control
- mobile automation
- UI automation
- large-scale test execution

---

# 1. STF (Smartphone Test Farm)

Repository
https://github.com/DeviceFarmer/stf

Description

STF is one of the most well-known open-source platforms for managing
Android devices remotely through a web browser.

It allows teams to control and debug smartphones and other Android
devices from a centralized web interface.

Features

- remote device control via browser
- real-time screen streaming
- device monitoring
- device allocation system
- WebSocket communication
- ADB integration

Architecture

Browser Dashboard
        │
        ▼
STF Server
        │
        ▼
ADB Provider
        │
        ▼
Android Devices

Use Cases

- mobile testing labs
- QA automation
- device compatibility testing

---

# 2. DeviceFarmer

Repository
https://github.com/DeviceFarmer

Description

DeviceFarmer is a continuation of the OpenSTF ecosystem and provides
tools to build and operate Android device farms.

It focuses on large-scale device management and remote debugging.

Key Capabilities

- Android device remote control
- device monitoring
- large device pools
- browser-based device management
- integration with CI pipelines

---

# 3. Appium Device Farm

Repository
https://github.com/AppiumTestDistribution/appium-device-farm

Description

Appium Device Farm is a plugin designed to manage automation sessions
for multiple devices simultaneously. :contentReference[oaicite:0]{index=0}

It allows teams to create and manage driver sessions for Android, iOS,
and other device types.

Features

- multi-device test execution
- automation session orchestration
- Appium integration
- scalable automation testing

Architecture

Appium Server
      │
      ▼
Device Farm Plugin
      │
      ▼
Automation Sessions
      │
      ▼
Devices / Emulators

---

# 4. GADS (Mobile Device Farm Platform)

Repository
https://github.com/shamanec/GADS

Description

GADS is an open-source self-hosted mobile device farm platform designed
as an alternative to AWS Device Farm or Firebase Test Lab. :contentReference[oaicite:1]{index=1}

It supports both Android and iOS devices.

Key Features

- remote device control
- real-time video streaming
- Appium automation support
- authentication system
- device provider architecture

Architecture

Hub
│
Provider
│
Devices

---

# 5. Android Farm (Kubernetes Device Farm)

Repository
https://github.com/agoda-com/android-farm

Description

Android Farm is an infrastructure project that deploys large Android
device farms using Kubernetes clusters. :contentReference[oaicite:2]{index=2}

Features

- emulator clusters
- distributed ADB services
- scalable infrastructure
- Docker based Android emulators
- Kubernetes orchestration

Architecture

Kubernetes Cluster
│
ADB Butler Services
│
Android Emulator Pods
│
Device Farm

---

# 6. Android Farm Operator

Repository
https://github.com/tinyzimmer/android-farm-operator

Description

A Kubernetes operator designed to manage Android device farms.

Capabilities

- manage emulator clusters
- manage physical devices
- automated infrastructure deployment
- device group management

---

# 7. VisionTasker (Research Automation)

Repository
https://github.com/AkimotoAyako/VisionTasker

Description

VisionTasker is an experimental mobile automation framework that
uses vision-based UI understanding to automate tasks on Android devices.

Features

- screen understanding
- automated UI interaction
- AI based task planning

---

# 8. Supporting Automation Tools

These are supporting tools commonly used in device farms.

Appium
https://github.com/appium/appium

UIAutomator2
https://github.com/appium/appium-uiautomator2-driver

scrcpy
https://github.com/Genymobile/scrcpy

ADB
https://developer.android.com/tools/adb

---

# 9. Related Commercial Platforms

These are paid services implementing similar device farm architectures.

AWS Device Farm
Firebase Test Lab
BrowserStack
SauceLabs

These services provide large-scale mobile device testing infrastructure.

---

# Conclusion

Building a scalable Android device farm requires combining multiple
components:

- ADB device control
- UI automation frameworks
- task orchestration systems
- distributed worker nodes
- device monitoring infrastructure
- web dashboards for control

Open-source projects such as STF, GADS, and Appium Device Farm provide
reference architectures for implementing such systems.



Learning Roadmap — Step-by-step (for a backend developer)
Phase 0 — Foundations

Read ADB docs; practice adb devices, adb shell input, screencap.

Phase 1 — Single device automation

Build Python scripts that run ADB commands (subprocess).

Add screenshot→opencv→tap loop (learn template matching & pytesseract). (see mergebot/example)

Phase 2 — Multi-device local lab (5–50 devices)

Use powered USB hubs; implement threadpool worker; local device manager.

Persist inventory & tasks as CSV (snapshot) and use Redis queue for runtime.

Phase 3 — Device farm software

Deploy STF locally to learn device providers and web UI.

Phase 4 — Scale & orchestration

Learn Kubernetes operator patterns (android-farm-operator) and how to run emulator pods at scale.

Phase 5 — Production-grade

Implement monitoring (Prometheus + Grafana), add secure access, robust recovery scripts, and CI integration.