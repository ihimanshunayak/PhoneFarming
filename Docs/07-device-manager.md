# Device Manager

Responsible for tracking connected devices.

## Responsibilities

device discovery
device status
device health
device logs

## Device Metadata

device id
model
android version
connection type


Device Manager — Responsibilities & Implementation
Responsibilities

Discovery (adb devices, adb over tcp).

Health checks (battery, last_seen, status).

Locking / assigning device to a task.

Reset / reinstall flows (uninstall test data, clear caches).

Logging & telemetry.

Discovery & metadata

Track serial, model, android_version, worker_node, connection_type (usb/tcp/emulator).

Example: use adb -s <serial> shell getprop ro.product.model for model.

Locking & assignment

Use central queue to assign tasks to worker; worker locks device in local LRU map.

If multiple tasks target same device, enforce transactional assignment (atomic operation in worker).

Health & auto-repair

Detect device flakiness (disconnect/reconnect cycles), reboot device, or mark for maintenance.

Automated firmware flash path if device repeatedly fails.

References: openstf device lifecycle & recommendations.