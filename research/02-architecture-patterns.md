# 02 — Architecture Patterns and System Design

## Common device-farm layers

1. **Device layer** — physical Android phones and emulators, USB hubs, powered connections, and host machines.
2. **Host / provider layer** — services close to devices. They discover devices, maintain ADB connectivity, collect telemetry, and execute approved test commands.
3. **Control plane** — API, scheduler, inventory, task state, authentication, audit records, dashboard, and reporting.

Separating these layers prevents the central API from needing to manage every USB detail directly.

## Reference flow

```text
Operator / CI
     |
Dashboard + API
     |
     +---- Inventory / Device Registry
     |
     +---- Scheduler / Task Queue
                    |
              Provider / Worker
                    |
                 ADB / Appium
                    |
               Android Device
                    |
            Logs / Screenshots
                    |
           Reporting / Monitoring
```

## Control-plane responsibilities
- Authenticate operators and CI jobs.
- Validate task definitions and authorization.
- Maintain device metadata and availability.
- Reserve devices for bounded test sessions.
- Dispatch jobs to eligible workers.
- Record task lifecycle and result artifacts.
- Expose status through API and dashboard.

## Provider / worker responsibilities
- Discover devices visible to its host.
- Maintain local connection state.
- Execute only validated task types.
- Enforce command and session timeouts.
- Collect screenshots, logs, and test results.
- Report health and task status.
- Recover safely after process or connection failures.

## Design principles
- Make task execution idempotent where possible.
- Prevent two workers owning the same device session.
- Use expiring device leases with heartbeat.
- Treat disconnects as normal state transitions.
- Keep APIs independent of a specific USB host.
- Store secrets outside source control.
- Keep an audit trail of operator actions and task execution.

## Mapping to this repository

The current codebase has modules for API, ADB, automation, device manager, network, queue, worker, vision, dashboard, and monitoring. Map each module to the responsibilities above before refactoring. A module name alone does not prove that the implementation meets the responsibility; inspect behavior and tests.

## References
- DeviceFarmer STF: https://github.com/DeviceFarmer/stf
- GADS: https://github.com/shamanec/GADS
- Agoda Android Farm: https://github.com/agoda-com/android-farm
- Android ADB: https://developer.android.com/tools/adb
