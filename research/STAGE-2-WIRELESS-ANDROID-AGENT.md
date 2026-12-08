# Stage 2 — Wireless Android Agent and Remote Device Fleet

**Status:** Planned — starts after Stage 1 completion  
**Repository:** https://github.com/ihimanshunayak/PhoneFarming  
**Scope:** Android phones that run the PhoneFarming Agent and connect to the platform over the internet, without requiring a continuously attached PC/USB ADB host.  
**Primary use cases:** Authorized remote app QA, managed test-device operations, diagnostics, and supported background/interactive test workflows.

---

## 1. Stage 2 objective

Extend the Stage 1 USB device farm into a hybrid platform that manages both:

1. **Local USB devices:** phones attached to a PC/provider host and controlled through ADB.
2. **Remote wireless devices:** phones with the PhoneFarming Android Agent installed; the Agent connects outbound to the central platform over the internet.

Both device types must appear in the same dashboard, use the same device registry, follow the same task lifecycle, and report results through the same control-plane contracts.

**The wireless phone does not need to be on the same Wi-Fi network as the server.** It needs a working internet connection through Wi-Fi or mobile data and an enrolled Agent. A SIM is optional if Wi-Fi is available. The design should not require a public IP address or inbound port forwarding on the phone.

## 2. Relationship to Stage 1

Stage 2 extends, rather than replaces, Stage 1.

| Capability | Stage 1 USB | Stage 2 Wireless |
|---|---|---|
| Device enrollment | Provider discovers ADB serial | User/admin enrolls Android Agent |
| Transport | USB + local ADB | Outbound authenticated internet connection |
| Execution process | Worker on PC/provider host | Agent app/service on Android |
| Device registry | Shared | Shared |
| Task schema/lifecycle | Shared | Shared |
| Scheduler and leases | Shared | Shared |
| Dashboard | Shared | Shared |
| Logs/results/artifacts | Shared contracts | Shared contracts |
| Device control capability | ADB/Appium/scrcpy, subject to setup | Android APIs and explicitly granted Agent capabilities |
| Remote interactive screen | Provider-hosted stream | Separate permissioned streaming/control capability |

The backend must not assume that every device supports the same actions. It must check the device's reported capabilities before scheduling a task.

## 3. Stage 2 architecture

```text
                     Operator / CI
                          |
                 Unified Dashboard / API
                          |
       +------------------+-------------------+
       |                  |                   |
 Unified Device      Task Scheduler       Auth / Audit
 Registry                |
       |             Durable Task Store
       |                  |
       +---------- Control Plane -------------+
                          |
                Secure Remote Gateway
                HTTPS + WSS / WebSocket
                          |
              Outbound authenticated sessions
                          |
           +--------------+----------------+
           |                               |
    Remote Android Agent A          Remote Android Agent B
    Wi-Fi / mobile data              Wi-Fi / mobile data
           |                               |
    Android APIs / approved          Android APIs / approved
    Agent capabilities               Agent capabilities
           |                               |
    Local execution + queue           Local execution + queue
           |                               |
    Results / telemetry / artifacts -> Control Plane

Stage 1 continues alongside Stage 2:

Control Plane -> USB Provider Hosts -> ADB -> USB Android Devices
```

### Central control plane

Reuse the Stage 1 components:

- Unified device registry.
- Task creation, validation, scheduling, and lifecycle.
- Device reservation and lease management.
- User authentication, authorization, and audit log.
- Artifact storage and result reporting.
- Dashboard and monitoring.

Add remote-agent-specific services:

- Agent enrollment and device identity.
- Credential issuance, rotation, and revocation.
- Remote connection/session gateway.
- Agent capability registry.
- Agent version and update policy.
- Remote heartbeat and last-seen tracking.
- Offline task policy and synchronization.

### Android Agent responsibilities

The Android application should:

- Enroll only after an explicit user/admin authorization flow.
- Generate or securely provision a unique device identity.
- Store credentials in Android Keystore where supported.
- Establish an outbound TLS connection to the control plane.
- Report heartbeat, Agent version, Android version, and supported capabilities.
- Receive a small task-available notification or fetch work through an authenticated API.
- Download and validate a complete task definition.
- Execute only allow-listed operations supported by the current Android version and granted permissions.
- Persist execution state locally so process/network interruptions can be recovered.
- Upload results, structured logs, and explicitly permitted screenshots.
- Support remote de-registration and credential revocation.

## 4. Android Agent application modules

Proposed Android application package structure:

```text
android-agent/
  app/
    enrollment/
    identity/
    keystore/
    connection/
    heartbeat/
    task_sync/
    task_store/
    execution/
    capabilities/
    permissions/
    diagnostics/
    artifacts/
    update/
    notifications/
    policy/
  core/
    api/
    models/
    security/
    logging/
  tests/
```

### Module responsibilities

| Module | Responsibility |
|---|---|
| Enrollment | Pair Agent with a platform account/device group using a short-lived enrollment code |
| Identity | Maintain immutable platform device ID and Agent installation identity |
| Keystore | Protect private keys/tokens using Android Keystore |
| Connection | TLS HTTPS and outbound WebSocket session/reconnect |
| Heartbeat | Report online/last-seen and health summaries |
| Task sync | Fetch, acknowledge, and synchronize task state |
| Task store | Persist pending/running/completed task records locally |
| Execution | Run validated, supported task types |
| Capabilities | Report available operations and permission state |
| Permissions | Explain and request user-approved Android permissions |
| Diagnostics | Collect allowed device/app health information |
| Artifacts | Upload approved logs, screenshots, and test outputs |
| Update | Check Agent compatibility and deliver signed, verified updates |
| Policy | Enforce organization policy, task allow-list, and revocation |

## 5. Enrollment and trust model

Do not use Developer Options as the identity or security mechanism. Developer Options and Wireless ADB are not substitutes for a managed remote Agent.

Recommended enrollment flow:

1. An administrator creates a short-lived, single-use enrollment token in the dashboard.
2. The user installs the signed PhoneFarming Agent APK through an approved distribution method.
3. The user opens the Agent and reviews the organization/device-lab enrollment information.
4. The Agent exchanges the short-lived token for a device-specific credential.
5. The Agent creates or provisions a key pair and protects the private key with Android Keystore where supported.
6. The server binds the Agent identity to an internal device ID and assigned group/policy.
7. The Agent reports its Android version, Agent version, connection state, and capabilities.
8. The dashboard displays the device as enrolled and online after the first authenticated heartbeat.

Security requirements:

- Enrollment tokens must expire quickly and be single-use.
- Do not embed a shared permanent API secret in the APK.
- Use per-device credentials and scoped authorization.
- Support credential rotation and immediate revocation.
- Detect duplicate/replayed enrollment requests.
- Log enrollment, policy changes, and de-registration.
- Never trust a client-reported device ID without validating its credential binding.

## 6. Network and task-delivery model

### Preferred connection pattern

The Agent initiates outbound connections to the service:

- HTTPS for enrollment, task fetch, result upload, and configuration.
- WSS/WebSocket for a live control session and low-latency events when available.
- FCM may be used as a wake-up/notification hint, not as the only durable task transport.

Do not require inbound connections to the phone. Do not expose ADB or an unauthenticated device-control port to the public internet.

### Reliable delivery

A network notification is not the task itself. The Agent must fetch the authoritative task record from the API.

Recommended flow:

1. Scheduler creates a task and assigns a device lease.
2. Server sends a task-available event when the Agent is connected.
3. Agent fetches task details over authenticated HTTPS.
4. Agent validates task ID, lease, expiry, policy, and capability requirements.
5. Agent acknowledges acceptance.
6. Agent persists the task before execution.
7. Agent reports start, progress, heartbeat, and final result.
8. Server validates the lease and records the terminal state.
9. On reconnect, Agent synchronizes outstanding task IDs and results.

Use unique task IDs, execution-attempt IDs, idempotency keys, lease expiry, and server-side state transitions. Define what happens if the phone loses internet mid-task.

## 7. Android platform limitations — design honestly

A normal Android application cannot be assumed to have unrestricted control over the whole phone.

Important constraints:

- Developer Options alone do not grant a normal app ADB privileges or unrestricted UI control.
- Wireless ADB pairing is a developer/debugging workflow, not the general remote-agent transport for arbitrary internet networks.
- Android background execution and Doze can delay background work.
- WorkManager is appropriate for deferrable, guaranteed background work, not continuous low-latency command execution.
- A foreground service may be appropriate for a user-visible ongoing session, but must follow current Android foreground-service type, permission, notification, and launch restrictions.
- FCM delivery can be delayed or affected by device state and priority rules; use it as a wake-up hint and reconcile with the server.
- Accessibility Service is a sensitive capability. Use it only for clearly disclosed, user-enabled accessibility or authorized UI-test workflows, respecting Android and app-store policy. It is not a universal unrestricted control API.
- Screen capture requires the Android-supported user-consent flow (for example, MediaProjection) and may need renewed consent depending on Android version/session.
- Some OEM battery managers may restrict background operation beyond standard Android behavior.
- Silent installation, arbitrary system settings changes, and full-device control generally require managed-device/device-owner privileges, OEM-specific support, or other explicit provisioning. Do not promise these capabilities for an ordinary APK.

Before building any feature, label it as one of:
1. Available to an ordinary app.
2. Available after runtime/user permission.
3. Available only during a visible foreground session.
4. Available only on company-owned managed devices with device-owner/enterprise provisioning.
5. Not supported on the target Android/OEM version.

## 8. Capability-based task scheduling

The scheduler must not send a task merely because a device is online.

Each Agent reports a capability document, for example:

```json
{
  "device_id": "device-uuid",
  "connection_type": "wireless_agent",
  "agent_version": "0.1.0",
  "android_api_level": 34,
  "capabilities": {
    "app_health_check": true,
    "app_launch": true,
    "appium_session": false,
    "screen_capture": "user_consent_required",
    "interactive_ui": "permission_and_foreground_session_required",
    "managed_device_actions": false
  }
}
```

This is an illustrative schema, not an existing repository response.

Task eligibility should consider:

- Device online/last-seen status.
- Agent version and protocol compatibility.
- Android API level and OEM restrictions.
- Required permissions and capabilities.
- Device health and battery/thermal state.
- Current lease and available execution slot.
- Organization policy and user consent.
- Network quality and task timeout.

The dashboard should explain why a device is ineligible instead of silently hiding it.

## 9. Unified device record

Extend the Stage 1 registry rather than creating a separate wireless device table with incompatible semantics.

Suggested fields:

| Field | Meaning |
|---|---|
| `device_id` | Internal immutable device ID |
| `connection_type` | `usb` or `wireless_agent` |
| `provider_id` | USB provider ID; null for standalone Agent |
| `agent_id` | Agent installation identity; null for USB-only device |
| `agent_version` | Installed Agent version |
| `android_version`, `api_level` | Android metadata |
| `connection_state` | Online, offline, reconnecting |
| `health_state` | Healthy, degraded, quarantined, unknown |
| `capabilities` | Supported operation/permission map |
| `last_seen_at` | Last authenticated heartbeat |
| `current_lease_id` | Current reservation |
| `policy_id` | Applied organization policy |

Do not treat phone number, SIM identity, or public IP address as the device's primary identity. They are not stable device identifiers and should not be collected unless a specific, lawful operational need exists.

## 10. Proposed remote Agent API contract

These endpoints are proposals to reconcile with Stage 1 APIs:

| Method | Endpoint | Purpose |
|---|---|---|
| POST | `/api/v1/agents/enroll` | Exchange one-time enrollment token |
| POST | `/api/v1/agents/{id}/heartbeat` | Authenticated Agent heartbeat |
| PUT | `/api/v1/agents/{id}/capabilities` | Update capability/permission state |
| GET | `/api/v1/agents/{id}/tasks/next` | Fetch eligible task |
| POST | `/api/v1/agents/{id}/tasks/{task_id}/ack` | Acknowledge task/lease |
| POST | `/api/v1/agents/{id}/tasks/{task_id}/progress` | Report progress |
| POST | `/api/v1/agents/{id}/tasks/{task_id}/complete` | Report result |
| POST | `/api/v1/agents/{id}/tasks/{task_id}/fail` | Report failure |
| POST | `/api/v1/agents/{id}/artifacts` | Upload authorized artifacts |
| POST | `/api/v1/agents/{id}/revoke` | Revoke Agent/device credential |

The Stage 1 task model should remain authoritative. These endpoints are transport-specific adapters, not a second task system.

## 11. Offline, battery, and recovery behavior

- Maintain a last-seen timestamp and explicit offline threshold.
- Reconnect with exponential backoff and jitter.
- Use a local durable task journal; do not lose execution state on process restart.
- Do not start a task if its lease is expired or policy has changed.
- Define whether a task may continue offline; default to pausing/cancelling operations that require server authorization.
- On reconnect, reconcile task state with the server before accepting new work.
- Avoid duplicate execution after a lost acknowledgement.
- Respect battery saver, charging state, thermal state, and user-defined operating windows.
- Provide an operator-visible reason when Android/OEM policy prevents background execution.

## 12. Remote screen and interactive control

Treat remote screen streaming as a separate opt-in capability, not a default property of every Agent.

- Use Android-supported screen-capture consent and session lifecycle.
- Make the session visible to the device user where required.
- Authenticate and authorize every viewer/controller.
- Do not retain streams by default.
- Apply short-lived session tokens and audit start/stop/viewer events.
- Prefer on-demand screenshots for diagnostics when continuous streaming is unnecessary.
- Measure data usage and allow policy-based quality limits.
- Use interactive control only for authorized testing and support sessions, with explicit user/device policy.

A remote Agent may support background diagnostics while not supporting full interactive screen control. Report these capabilities separately.

## 13. AI integration after reliable Agent foundations

AI is an intelligence layer over validated device capabilities; it must not bypass the Agent's permissions or task policy.

Useful Stage 2 AI features:

- Natural-language creation of approved QA workflows.
- Log clustering and error summarization across devices.
- Screenshot comparison and visual regression assistance.
- Device anomaly detection using heartbeat, battery, thermal, and failure history.
- Test result summaries and likely root-cause suggestions.
- Agent compatibility and rollout-risk analysis.

AI-generated plans must be converted to validated task schemas. The execution service must enforce permissions and allow-lists. Require human approval for destructive or sensitive actions.

## 14. Security and privacy requirements

- TLS for all remote communication.
- Per-device credentials, least privilege, rotation, and revocation.
- Android Keystore for protected key material where supported.
- Signed and verified Agent updates.
- Enrollment rate limits and abuse detection.
- Strict server-side task validation and lease ownership checks.
- Audit enrollment, commands, screen sessions, policy changes, and revocation.
- Avoid collecting phone numbers, contacts, messages, personal files, or unrelated user data.
- Use dedicated company-owned or explicitly authorized devices and synthetic test accounts.
- Mask secrets and personal information in screenshots/logs.
- Define retention/deletion policies for all artifacts.
- Provide a clear uninstall/de-registration path.

## 15. Test plan and acceptance criteria

### Agent tests

- Enrollment token expiry, single-use behavior, and replay rejection.
- Credential persistence and revocation.
- Network loss/reconnect with backoff.
- Duplicate notification and duplicate task delivery.
- Process death/restart and local task journal recovery.
- Android Doze/battery saver behavior.
- Permission granted, denied, and revoked cases.
- Android API-level and OEM compatibility matrix.
- Agent update verification and rollback strategy.

### End-to-end tests

- Enroll a phone on a different network from the server.
- Verify it appears in the same dashboard as USB devices.
- Assign a supported, non-destructive QA task.
- Execute and report a result.
- Disable internet during execution and verify the documented recovery policy.
- Reconnect and verify no duplicate execution.
- Revoke the Agent credential and verify the device can no longer authenticate.
- Verify capability-based scheduling excludes unsupported devices.
- Verify remote screen access requires the appropriate user consent and role.

### Stage 2 completion gate

- [ ] Android Agent can be installed and enrolled securely.
- [ ] Device works over Wi-Fi or mobile data without a continuously attached PC.
- [ ] No inbound public phone port or exposed ADB port is required.
- [ ] Agent identity and credentials are device-scoped and revocable.
- [ ] Wireless and USB devices share one registry and dashboard.
- [ ] Both connection types use the same task schema and lifecycle.
- [ ] Scheduler checks capability, permission, health, and lease before dispatch.
- [ ] Offline/reconnect and duplicate-delivery behavior is tested.
- [ ] Agent permissions and Android limitations are documented.
- [ ] Remote interactive screen functionality is separately consented and authorized.
- [ ] Security, privacy, audit, and update requirements pass review.

## 16. Stage 2 implementation order

1. Freeze and version the Stage 1 device/task/provider API contracts.
2. Define Agent identity, enrollment, credential lifecycle, and revocation.
3. Build a minimal Android Agent that enrolls and reports heartbeat/capabilities.
4. Add secure outbound connection and reconnect behavior.
5. Implement durable task fetch/ack/result synchronization.
6. Add a small allow-listed set of background QA/diagnostic tasks.
7. Integrate remote Agent devices into the existing device registry and dashboard.
8. Add permission-aware interactive testing only where Android supports it.
9. Add optional screen capture/streaming with user consent.
10. Complete Android version/OEM compatibility, security, privacy, and scale tests.
11. Add AI-assisted analysis after task/result data is reliable.

## 17. Official Android and infrastructure references

- Android background execution limits: https://developer.android.com/about/versions/oreo/background
- WorkManager: https://developer.android.com/topic/libraries/architecture/workmanager
- Foreground services: https://developer.android.com/develop/background-work/services/foreground-services
- Android Doze and App Standby: https://developer.android.com/training/monitoring-device-state/doze-standby
- Firebase Cloud Messaging: https://firebase.google.com/docs/cloud-messaging
- Android Keystore: https://developer.android.com/privacy-and-security/keystore
- MediaProjection: https://developer.android.com/media/grow/media-projection
- Accessibility services: https://developer.android.com/guide/topics/ui/accessibility/service
- Android Enterprise / dedicated devices: https://developers.google.com/android/management
- Android Debug Bridge and wireless debugging: https://developer.android.com/tools/adb

---

**Stage boundary:** Stage 2 starts only after Stage 1 has a stable shared device registry, task state machine, authorization model, durable task/result storage, and dashboard. The Android Agent must integrate through those contracts; it must not create a parallel scheduler or separate dashboard.
