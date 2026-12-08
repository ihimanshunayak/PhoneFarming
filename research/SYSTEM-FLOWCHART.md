# PhoneFarming — System Flowcharts

> Purpose: an authorized Android device lab for app QA, compatibility testing, UI regression, diagnostics, and controlled fleet operations.
>
> Scope excludes artificial engagement, fake views/followers, ad-click manipulation, account abuse, platform-safeguard bypasses, and anti-detection systems.

## 1. Overall system architecture

The USB provider and wireless Android Agent are two device-connection methods. They share one control plane, device registry, task contract, scheduler, results pipeline, and dashboard.

```mermaid
flowchart TB
    OP[Operator / QA Engineer] --> UI[Web Dashboard]
    UI --> API[FastAPI Control Plane]

    API --> AUTH[Authentication and Authorization]
    API --> REG[Central Device Registry]
    API --> TASK[Task API and Validation]
    API --> SCHED[Capability-aware Scheduler]
    API --> OBS[Monitoring and Audit Logs]

    TASK --> DB[(Transactional Database)]
    SCHED --> DB
    REG --> DB
    TASK --> Q[(Durable Task Queue)]
    SCHED --> Q

    Q --> DISPATCH{Eligible device connection}
    DISPATCH --> USB[USB Provider Host]
    DISPATCH --> WIRELESS[Wireless Android Agent]

    USB --> ADB[ADB Connection]
    ADB --> EXEC[Common Device Executor]
    WIRELESS --> SECURE[Authenticated outbound connection]
    SECURE --> EXEC

    EXEC --> POLICY[Permission and Capability Checks]
    POLICY --> RUN[Approved QA Task Execution]
    RUN --> ART[Logs / Screenshots / Test Artifacts]
    ART --> RESULT[Result Reporter]
    RESULT --> DB
    RESULT --> OBS
    OBS --> UI
    DB --> UI
```

## 2. Stage 1 — USB-connected device discovery and enrollment

A provider process runs on each authorized PC. It discovers attached Android devices through ADB and reports device identity, connection state, and supported capabilities to the control plane.

```mermaid
flowchart TD
    START([Provider host starts]) --> CHECK[Check ADB installation and server]
    CHECK --> SCAN[Scan connected USB devices]
    SCAN --> FOUND{Device detected?}
    FOUND -- No --> WAIT[Wait and scan again]
    WAIT --> SCAN
    FOUND -- Yes --> AUTH{ADB authorization granted?}
    AUTH -- No --> NEED[Mark unauthorized and show operator action]
    NEED --> WAIT
    AUTH -- Yes --> INFO[Read device ID and basic device information]
    INFO --> HEALTH[Run health and connectivity checks]
    HEALTH --> CAPS[Detect supported capabilities]
    CAPS --> REG[Register or update device in central registry]
    REG --> READY[Mark device available when healthy]
    READY --> WATCH[Monitor disconnects and state changes]
    WATCH --> SCAN
```

## 3. Stage 1 — USB task execution

```mermaid
flowchart TD
    QA[QA engineer creates approved test task] --> API[Task API validates schema and policy]
    API --> SAVE[(Persist task in database)]
    SAVE --> QUEUE[Publish task to durable queue]
    QUEUE --> SCHED[Scheduler evaluates eligible devices]
    SCHED --> CAP[Check device capabilities and health]
    CAP --> ELIGIBLE{Eligible device available?}
    ELIGIBLE -- No --> PEND[Keep task pending or report no capacity]
    PEND --> SCHED
    ELIGIBLE -- Yes --> LEASE[Atomically reserve device and lease task]
    LEASE --> SEND[Send task to USB provider]
    SEND --> ACK{Provider acknowledges?}
    ACK -- No --> RETRY[Expire lease and retry by policy]
    RETRY --> SCHED
    ACK -- Yes --> EXEC[Common Device Executor runs approved steps]
    EXEC --> REPORT[Report status, logs, and artifacts]
    REPORT --> STORE[(Persist result and artifact references)]
    STORE --> RELEASE[Release device reservation]
    RELEASE --> DONE[Update dashboard and audit trail]
```

## 4. Stage 2 — Wireless Android Agent enrollment

The Agent initiates an authenticated outbound connection. No public IP or inbound port-forwarding on the phone is required. Wi-Fi or mobile data can provide connectivity; a SIM is not mandatory when Wi-Fi is available.

```mermaid
flowchart TD
    ADMIN[Administrator creates short-lived enrollment token] --> INSTALL[Install Agent APK on owned test phone]
    INSTALL --> CONSENT[User reviews and grants supported permissions]
    CONSENT --> VALID{Enrollment token valid and not expired?}
    VALID -- No --> DENY[Reject enrollment and request a new token]
    VALID -- Yes --> ID[Create or bind device identity]
    ID --> CREDS[Issue scoped device credentials]
    CREDS --> CONNECT[Agent opens authenticated outbound connection]
    CONNECT --> HB[Send heartbeat and capability report]
    HB --> REG[Register or update central device registry]
    REG --> READY[Device becomes eligible when policy and health checks pass]
    READY --> POLL[Maintain connection / receive task notification]
    POLL --> TASK[Receive task assignment]
    TASK --> CHECK[Validate task allow-list, permissions, and capabilities]
    CHECK --> EXEC[Run supported task through common executor]
    EXEC --> REPORT[Upload status, logs, and permitted artifacts]
    REPORT --> API[Control plane stores results]
    API --> POLL
```

## 5. Shared task lifecycle and state machine

Both USB and wireless devices use the same task lifecycle. A task is never considered complete merely because it was dispatched; the executor must acknowledge and report its final outcome.

```mermaid
stateDiagram-v2
    [*] --> CREATED
    CREATED --> VALIDATED: schema and policy pass
    CREATED --> REJECTED: invalid or disallowed
    VALIDATED --> QUEUED: persisted
    QUEUED --> LEASED: scheduler reserves device
    LEASED --> ASSIGNED: dispatch to provider or Agent
    ASSIGNED --> RUNNING: executor acknowledges
    ASSIGNED --> RETRY_WAIT: acknowledgement timeout
    RUNNING --> SUCCEEDED: successful result
    RUNNING --> FAILED: execution error
    RUNNING --> CANCELLED: authorized cancellation
    FAILED --> RETRY_WAIT: retryable and within policy
    RETRY_WAIT --> QUEUED: retry scheduled
    LEASED --> QUEUED: lease expires before execution
    SUCCEEDED --> [*]
    REJECTED --> [*]
    CANCELLED --> [*]
```

## 6. Shared task dispatch sequence

```mermaid
sequenceDiagram
    actor QA as QA Engineer
    participant UI as Dashboard
    participant API as Control Plane
    participant DB as Transactional DB
    participant SCH as Scheduler
    participant DEV as USB Provider / Wireless Agent
    participant EX as Common Device Executor

    QA->>UI: Create approved QA task
    UI->>API: Submit task
    API->>API: Authenticate, authorize, validate policy
    API->>DB: Persist task
    API-->>UI: Task accepted
    SCH->>DB: Find pending tasks and eligible devices
    SCH->>DB: Atomically lease task and reserve device
    SCH->>DEV: Dispatch task assignment
    DEV-->>SCH: Acknowledge assignment
    DEV->>EX: Execute supported task
    EX-->>DEV: Status, logs, artifacts
    DEV->>API: Report progress and final result
    API->>DB: Persist result and release reservation
    API-->>UI: Update task and device state
```

## 7. Main components and responsibilities

| Component | Responsibility |
|---|---|
| Dashboard | Device inventory, task creation, progress, results, and operator actions |
| Control Plane API | Authentication, authorization, validation, registry and task APIs |
| Device Registry | Device identity, connection type, health, capabilities, and last-seen state |
| Transactional Database | Durable task state, leases, device reservations, audit metadata |
| Durable Queue | Dispatch notifications; not the source of truth for task state |
| Scheduler | Selects eligible devices using health, capabilities, availability, and policy |
| USB Provider | ADB discovery and task transport for USB-connected devices |
| Wireless Agent | Secure outbound enrollment, heartbeat, task receipt, and result reporting |
| Common Device Executor | Shared task contract and execution interface |
| Artifact Storage | Stores screenshots, logs, and test output outside the transactional task tables |
| Monitoring | Health, latency, task outcomes, disconnects, and audit events |

## 8. Important engineering rules

1. **One control plane:** USB and wireless devices must use the same registry, task schema, scheduler, result model, and dashboard.
2. **Durable task state:** use a transactional database for task state and atomic claims/leases. An in-memory queue or CSV file is not a production source of truth.
3. **Capability-aware scheduling:** dispatch only tasks supported by the device, Android version, connection method, permissions, and installed tooling.
4. **Lease and recovery:** every assignment needs an expiry/heartbeat strategy so disconnected providers do not leave tasks permanently stuck.
5. **Explicit authorization:** enrollment, task execution, screen capture, and sensitive controls must follow user consent, Android permission requirements, and administrator policy.
6. **Least privilege:** use scoped credentials, TLS, credential rotation, audit logs, and allow-listed task types.
7. **Honest Android limits:** Developer Options and ADB do not provide unrestricted remote control. Wireless Agent behavior is constrained by Android permissions, background execution limits, Doze, foreground-service rules, and user-consent requirements for protected APIs.
8. **Artifact separation:** store large screenshots and logs in file/object storage; persist references and metadata in the database.
9. **AI is advisory:** AI may help draft QA workflows, summarize logs, compare screenshots, and detect anomalies. It must not bypass permissions, authorization, or task allow-lists.
10. **Test before scale:** validate reconnects, duplicate delivery, lease expiry, device reboot, network loss, permission denial, and partial artifact uploads before adding more devices.

## 9. Recommended implementation order

1. Stabilize USB discovery and provider lifecycle.
2. Implement central device registry and heartbeat.
3. Define the shared task schema and state machine.
4. Add transactional task claims, leases, retries, and idempotent result reporting.
5. Implement the common device executor and a small allow-listed QA task set.
6. Connect the dashboard to the central registry and task APIs.
7. Add monitoring, audit logs, and failure-recovery tests.
8. Only after Stage 1 acceptance gates pass, build the Android Agent and wireless enrollment flow.
9. Reuse the same executor contract and task lifecycle for Stage 2.

## 10. Acceptance gates

### Stage 1 — USB

- Multiple provider hosts can register devices without duplicate device identities.
- Unauthorized or disconnected devices are not schedulable.
- Task claims are atomic; one task is not concurrently leased to multiple devices.
- Provider restart and USB disconnect recover through lease expiry and rescheduling.
- Results, logs, and artifact references remain available after API/worker restart.
- Dashboard state is based on the central registry, not only the dashboard machine's local ADB scan.

### Stage 2 — Wireless

- Agent enrollment tokens are short-lived, single-use, and scoped.
- Agent connects outbound over TLS and can reconnect after network changes.
- Heartbeat expiry marks devices offline and releases stale reservations safely.
- Agent executes only explicitly supported, authorized task types.
- Permission denial and Android background restrictions produce clear capability/status reporting.
- Wireless devices appear in the same registry and dashboard as USB devices.

## References

- [Android Debug Bridge (ADB)](https://developer.android.com/tools/adb)
- [Android background execution limits](https://developer.android.com/about/versions/oreo/background)
- [Android foreground services](https://developer.android.com/develop/background-work/services/foreground-services)
- [Appium documentation](https://appium.io/docs/en/latest/)
- [scrcpy](https://github.com/Genymobile/scrcpy)
- [DeviceFarmer STF](https://github.com/DeviceFarmer/stf)
