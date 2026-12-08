# 06 — Device Discovery, Health, and Fleet Operations

## Device identity and registry

Use the ADB serial as the transport identity, supplemented by an internal immutable device ID. Store descriptive metadata separately from transient runtime state.

Suggested fields:
- Internal device ID and ADB serial.
- Model, manufacturer, Android version, API level, ABI, screen resolution.
- Provider/host ID and USB port/path when available.
- First-seen and last-seen timestamps.
- Current connection state and health summary.
- Reservation owner and lease expiry.
- Tags such as lab, project, or test capability.

Avoid storing personal phone data. Use dedicated lab devices and a managed enrollment process.

## Discovery and reconnect loop
1. Poll or subscribe to ADB device state.
2. Normalize the response into a device record.
3. Detect new, missing, unauthorized, and offline devices.
4. Collect metadata only when a device is connected and authorized.
5. Apply reconnect backoff to avoid tight loops.
6. Emit state-change events.
7. Reconcile registry state periodically.

## Health checks

Useful checks include:
- ADB transport connectivity.
- Device boot completion.
- Battery level and charging state (where accessible).
- Free storage and memory pressure.
- Temperature/thermal status where exposed.
- Test-agent availability.
- Last successful heartbeat.
- USB hub/host connectivity.

A device can be connected but unhealthy for a particular test; model readiness as more than a single boolean.

## Operational safeguards
- Label physical devices and USB ports.
- Keep powered USB capacity within the hub's rated limits.
- Use stable cables and ventilated device mounting.
- Track host OS and ADB server versions.
- Provide a quarantine state for unstable devices.
- Maintain a manual release process for stuck sessions.
- Do not silently reset or wipe devices.

## References
- ADB documentation: https://developer.android.com/tools/adb
- ADB Device Farm: https://github.com/duarteenc/adb-device-farm
- DeviceFarmer: https://github.com/DeviceFarmer/stf
