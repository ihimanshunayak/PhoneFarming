# Stage 1 — Complete USB-Connected Android Device Farm

**Status:** Planned  
**Priority:** Build first  
**Repository:** https://github.com/ihimanshunayak/PhoneFarming  
**Scope:** Physical Android phones connected to one or more PC/worker hosts through USB (ADB).  
**Primary use cases:** Authorized Android app QA, UI regression, compatibility testing, diagnostics, device inventory, and controlled test execution.

---

## 1. Stage 1 objective

Build a reliable, complete USB-connected Android device-farm system before starting the wireless Android Agent.

In Stage 1, phones are physically connected to a PC/worker host. The host runs the local device provider, discovers devices through ADB, maintains their connection state, executes approved tasks, and reports results to the central API/dashboard.

The system must support multiple PC hosts so that device capacity can grow by adding worker machines rather than forcing every phone onto one PC.

**Stage 1 is the foundation for Stage 2.** The device registry, task lifecycle, task API, result reporting, permissions, and dashboard should be designed so a future remote Android Agent can use the same control plane. However, Stage 1 does not include a standalone internet-connected Android Agent.

## 2. Scope and non-goals

### Included

- USB device discovery through ADB.
- Device identity, metadata, status, health, and reconnect handling.
- One or more local provider/worker hosts.
- Per-device execution isolation and device reservation.
- Task creation, validation, scheduling, execution, cancellation, retry, and result reporting.
- App installation and launch for authorized test applications.
- Structured UI testing using Appium where appropriate.
- Operator screen mirroring and troubleshooting using scrcpy or an evaluated equivalent.
- Screenshots, logs, test artifacts, and device telemetry.
- Dashboard for device groups, fleet status, task progress, and results.
- CSV import/export for operator-friendly device/task data.
- Durable runtime task state and audit records.
- Authentication, authorization, and safe command boundaries.
- Monitoring, deployment, test coverage, and operational documentation.

### Explicitly deferred to Stage 2

- An Android APK/Agent that independently registers with the cloud.
- Devices operating from arbitrary remote networks without a PC/ADB host.
- SIM/mobile-data-based device connectivity.
- Remote Agent enrollment, credentials, heartbeat, command channel, and update mechanism.
- Android background execution and battery-optimization handling for the Agent.

### Out of scope

The product is for authorized device management and app testing. Do not implement fake engagement, artificial followers/views/likes/comments, ad-click manipulation, account farming, platform safeguard evasion, or anti-detection functionality.

## 3. Stage 1 architecture

```text
                     Operator / CI
                          |
                 Web Dashboard / API
                          |
       +------------------+-------------------+
       |                  |                   |
 Device Registry     Task Scheduler       Auth / Audit
       |                  |
       |             Durable Task Store
       |                  |
       +---------- Control Plane -------------+
                          |
                 Provider Registration
                          |
          +---------------+----------------+
          |                                |
   USB Provider Host A              USB Provider Host B
   Local Provider Service           Local Provider Service
          |                                |
       ADB Server                       ADB Server
          |                                |
   Powered USB Hub(s)               Powered USB Hub(s)
          |                                |
   Android Devices                  Android Devices
          |                                |
   Appium / ADB / scrcpy             Appium / ADB / scrcpy
          |                                |
   Logs / Screenshots / Results     Logs / Screenshots / Results
          +---------------+----------------+
                          |
                  Results / Telemetry
                          |
                 Dashboard / Reports
```

### Control plane responsibilities

- Expose authenticated APIs and the dashboard.
- Maintain canonical device records independent of the host process.
- Register provider hosts and track their health.
- Validate task definitions and device eligibility.
- Atomically reserve a device and assign a task.
- Track task state transitions and execution attempts.
- Store results, logs, screenshots, and audit events.
- Notify the dashboard about state changes.

### USB provider host responsibilities

- Run on a PC physically connected to Android devices.
- Discover devices using ADB.
- Normalize ADB states such as `device`, `offline`, and `unauthorized`.
- Collect device metadata when authorized.
- Maintain local device-to-worker mapping.
- Execute only supported and validated task types.
- Apply per-device and per-host concurrency limits.
- Capture logs, screenshots, and execution results.
- Report heartbeats, device health, and task state.
- Recover safely after ADB, USB, device, or process interruptions.

## 4. Repository mapping — reuse and repair before rewriting

The repository already contains initial modules for these responsibilities. Treat this table as a mapping to review and complete, not proof that every feature is production-ready.

| Existing path | Stage 1 responsibility | Required action |
|---|---|---|
| `src/adb/adb_client.py` | ADB command transport | Harden subprocess handling, timeouts, output, exit codes, and serial targeting |
| `src/device_manager/discovery.py` | USB discovery | Normalize ADB states and detect add/remove/state-change events |
| `src/device_manager/device_state.py` | Device lifecycle | Define validated state transitions |
| `src/device_manager/device_info.py` | Device metadata | Collect model, manufacturer, Android/API version, ABI, resolution where available |
| `src/device_manager/health_check.py` | Device health | Add explicit health checks and health reasons |
| `src/device_manager/auto_reconnect.py` | Recovery | Use bounded exponential backoff; avoid tight reconnect loops |
| `src/worker/device_worker.py` | Per-device execution | Make task lifecycle and result reporting consistent |
| `src/worker/worker_pool.py` | Host concurrency | Enforce host/device limits and clean worker shutdown |
| `src/automation/task_script.py` | Test workflow execution | Validate task schema; use allow-listed actions |
| `src/automation/appium_client.py` | Structured UI tests | Manage sessions, capabilities, waits, and teardown |
| `src/automation/ui_actions.py` | UI action abstraction | Separate test actions from transport details |
| `src/vision/` | Visual checks | Use OCR/template matching only where deterministic selectors are unavailable |
| `src/queue/task_queue.py` | Task scheduling | Replace in-memory-only runtime state with durable claims and leases |
| `src/api/routes/devices.py` | Device APIs | Serve unified registry, not only a fresh local ADB scan |
| `src/api/routes/tasks.py` | Task APIs | Add validated lifecycle and atomic claim/report contracts |
| `src/network/auth.py` | Authentication | Remove insecure defaults; persist/rotate scoped credentials |
| `src/dashboard/` | Operator UI | Build fleet grid, device details, task views, logs, and filters |
| `src/monitoring/` | Metrics/alerts | Verify metric registration and expose operational health |

Before implementation, re-open each current file and test its behavior. Do not infer completeness from filenames or comments.

## 5. Device identity and registry

Use two identifiers:

- **Internal device ID:** immutable UUID generated by the platform.
- **ADB serial:** transport identifier observed by the provider host.

Do not use a list index, USB port label, or CSV row number as a device identity.

Recommended device record:

| Field | Meaning |
|---|---|
| `device_id` | Internal immutable ID |
| `adb_serial` | ADB transport serial |
| `provider_id` | PC/worker host currently responsible |
| `connection_type` | `usb` in Stage 1 |
| `model`, `manufacturer` | Device model information |
| `android_version`, `api_level` | Android version |
| `abi`, `resolution` | Test capability metadata |
| `adb_state` | `device`, `offline`, `unauthorized`, or missing |
| `health_state` | `healthy`, `degraded`, `quarantined`, `unknown` |
| `first_seen_at`, `last_seen_at` | Discovery timestamps |
| `current_lease_id` | Current reservation, if any |
| `tags` | Lab, project, model group, test capabilities |

A device can be connected but not ready for a test. Keep transport state, health state, and availability as separate concepts.

## 6. Task model and lifecycle

Use a documented state machine:

```text
DRAFT -> VALIDATED -> QUEUED -> RESERVED -> RUNNING
                                            |-> SUCCEEDED
                                            |-> FAILED
                                            |-> TIMED_OUT
                                            |-> CANCELLED

QUEUED / RESERVED -> CANCELLED
RESERVED -> QUEUED (lease expires and safe requeue is allowed)
```

Every transition must record task ID, attempt, timestamp, actor/worker, and reason.

Minimum task fields:

- `task_id`: immutable ID.
- `task_type`: allow-listed test operation.
- `target_device_id` or explicit eligible-device selector.
- `payload`: validated parameters, not arbitrary shell text.
- `priority`, `created_at`, `deadline_at`.
- `status`, `attempt`, `max_attempts`.
- `lease_id`, `lease_expires_at`, `worker_id`.
- `started_at`, `finished_at`, `result_summary`, `error_code`.

### Reliability requirements

- A worker must claim a task atomically.
- A device must have at most one exclusive interactive session at a time.
- Use lease expiry and heartbeat to recover abandoned work.
- Make safe operations idempotent or protect them with an idempotency key.
- Do not blindly retry deterministic app/test failures.
- Distinguish test failure from infrastructure failure.
- Keep an execution-attempt record even when a task is retried.

## 7. CSV and runtime storage

CSV remains useful for human editing and bulk import/export. It should not be the concurrent runtime queue.

Recommended approach:

1. Define and document `devices.csv` and `tasks.csv` schemas.
2. Validate every imported row and report row-specific errors.
3. Import valid rows into the runtime database.
4. Use transactions/leases for runtime claims and state changes.
5. Export snapshots to CSV for review and backup.

For a single-host prototype, SQLite with transactions can be sufficient. For multiple provider hosts and concurrent control-plane services, use PostgreSQL or another shared transactional store. Store large screenshots/videos in artifact/object storage rather than database rows.

## 8. API contract — Stage 1 baseline

Proposed endpoints; reconcile them with the current FastAPI routes before implementation:

| Method | Endpoint | Purpose |
|---|---|---|
| POST | `/api/v1/providers/register` | Register a USB provider host |
| POST | `/api/v1/providers/{id}/heartbeat` | Provider health/heartbeat |
| GET | `/api/v1/providers/{id}/devices` | Provider's current device snapshot |
| POST | `/api/v1/devices/reconcile` | Report discovered device changes |
| GET | `/api/v1/devices` | Query central device registry |
| GET | `/api/v1/devices/{id}` | Device details and current state |
| POST | `/api/v1/devices/{id}/reserve` | Reserve device for a bounded session |
| POST | `/api/v1/tasks` | Create and validate task |
| POST | `/api/v1/tasks/{id}/claim` | Atomic task claim/lease |
| POST | `/api/v1/tasks/{id}/start` | Mark execution started |
| POST | `/api/v1/tasks/{id}/complete` | Report terminal success/result |
| POST | `/api/v1/tasks/{id}/fail` | Report failure and classification |
| POST | `/api/v1/tasks/{id}/heartbeat` | Extend task/device lease |
| POST | `/api/v1/tasks/{id}/cancel` | Request cancellation |

All provider endpoints must authenticate the provider and authorize its scope. Do not expose ADB directly to the public internet.

## 9. Dashboard requirements

### Fleet overview

- Total devices, online, offline, unauthorized, busy, degraded, and quarantined.
- Filter by provider host, group, model, Android version, tag, and state.
- Search by internal ID or ADB serial.
- Last-seen time and health reason.

### Device detail

- Device metadata and provider host.
- Connection/health history.
- Authorized live screen view.
- Recent tasks, logs, and screenshots.
- Reserve/release controls with role checks.
- Quarantine/recovery actions with audit records.

### Task operations

- Create a task from an approved template.
- Select a device or eligible device group.
- Show queue position, worker, attempt, duration, and result.
- Cancel queued/running work safely.
- Inspect logs and artifacts.

## 10. Screen, automation, and artifact strategy

- **ADB:** discovery, package install, logs, screenshots, and supported device commands.
- **Appium:** repeatable app UI testing and regression suites.
- **scrcpy:** operator-facing interactive screen mirroring/troubleshooting; evaluate its resource usage before large grids.
- **Vision/OCR:** assist visual assertions when stable accessibility/resource selectors are not available.

Do not promise that every device can stream full-motion video simultaneously at any scale. Measure bandwidth, host CPU/GPU, USB throughput, encoding cost, and dashboard rendering. Provide selectable preview quality and on-demand full-resolution views.

## 11. Security and operational requirements

- Authenticate dashboard users, provider hosts, and API clients.
- Use role-based permissions for install, file transfer, shell, reset, and interactive control.
- Never ship default production secrets.
- Use TLS for control-plane communication.
- Keep ADB bound to trusted local interfaces; do not expose ADB ports publicly.
- Validate task payloads against strict schemas and allow-listed operations.
- Keep audit records for who initiated a task and which device/provider executed it.
- Use dedicated, owned/authorized lab phones and synthetic test data.
- Mask secrets and personal information in artifacts.
- Define artifact retention and deletion policies.
- Quarantine unstable devices rather than repeatedly rebooting or wiping them automatically.
- Label phones, cables, USB ports, hubs, and provider hosts.
- Respect powered USB hub and host-controller limits; test thermals and power draw.

## 12. Test plan and acceptance criteria

### Unit tests

- ADB output parsing for attached, offline, unauthorized, and removed devices.
- Device state transition validation.
- Device identity stability.
- Task schema validation and state transitions.
- Atomic claim and lease expiry.
- Retry classification and cancellation.
- Provider authentication and authorization.
- CSV validation and import/export.

### Integration tests

- Attach and remove a physical phone while discovery is running.
- Reconnect after USB cable interruption.
- Run an approved test task on one device and collect logs/screenshots.
- Run independent tasks on multiple devices concurrently.
- Ensure two workers cannot reserve the same device.
- Restart API/worker processes and recover durable task/device state.
- Verify dashboard reflects device and task state changes.
- Verify provider cannot access another provider's devices without authorization.

### Stage 1 completion gate

Stage 1 is complete only when:

- [ ] USB devices are discovered and assigned stable internal IDs.
- [ ] Multiple provider PCs can register with one control plane.
- [ ] Device status and health are reconciled centrally.
- [ ] A task can be created, validated, claimed, executed, and reported end-to-end.
- [ ] Device reservation prevents conflicting interactive sessions.
- [ ] Task state survives service restart.
- [ ] Disconnects and provider restarts are handled without corrupting task state.
- [ ] Dashboard shows fleet, device detail, task progress, and artifacts.
- [ ] Authentication and audit logging are enabled and tested.
- [ ] A repeatable physical-device integration test suite passes.
- [ ] Operational setup, recovery, and backup procedures are documented.

## 13. Stage 1 implementation order

1. Audit/fix API contracts, authentication, and existing runtime entry points.
2. Stabilize ADB client and USB discovery.
3. Implement provider registration and central device registry.
4. Define task/device state machines and durable storage.
5. Implement atomic device reservation and task claim/lease.
6. Stabilize per-device worker execution and result reporting.
7. Integrate Appium and approved automation templates.
8. Add screenshot/log/artifact pipeline and optional screen streaming.
9. Complete dashboard fleet and task views.
10. Add metrics, integration tests, deployment checks, and operator documentation.

## 14. Reference projects and documentation

Use these as engineering references, not as code to copy blindly:

- Android ADB: https://developer.android.com/tools/adb
- Appium: https://github.com/appium/appium
- Appium documentation: https://appium.io/docs/en/latest/
- scrcpy: https://github.com/Genymobile/scrcpy
- DeviceFarmer / STF: https://github.com/DeviceFarmer/stf
- GADS: https://github.com/shamanec/GADS
- ADB Device Farm: https://github.com/duarteenc/adb-device-farm
- Android device-farm research catalogue: [../research/01-open-source-projects.md](01-open-source-projects.md)
- Queue and lease patterns: [../research/05-queues-scheduling-and-device-allocation.md](05-queues-scheduling-and-device-allocation.md)
- Device operations: [../research/06-device-discovery-and-fleet-operations.md](06-device-discovery-and-fleet-operations.md)
- Security baseline: [../research/09-licensing-security-and-responsible-use.md](09-licensing-security-and-responsible-use.md)

---

**Stage boundary:** Do not start Stage 2 Android Agent implementation until the Stage 1 control plane, device registry, task contract, authorization, and result lifecycle are stable. Stage 1 must expose clean interfaces that Stage 2 can reuse.
