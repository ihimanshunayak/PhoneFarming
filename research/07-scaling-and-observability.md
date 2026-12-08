# 07 — Scaling, Infrastructure, and Observability

## Scale by measuring bottlenecks

Do not choose a target fleet size from CPU estimates alone. Measure real devices, USB topology, host capacity, streaming traffic, test concurrency, and failure rates.

Potential bottlenecks:
- USB controller/hub bandwidth and power.
- ADB server/host process load.
- Screen streaming CPU and network bandwidth.
- Appium session concurrency.
- Queue/database contention.
- Artifact storage and upload bandwidth.
- Thermal and physical space constraints.

## A staged scaling plan
1. One host, a few physical devices: validate discovery, state, command timeouts, and logs.
2. One host, a small controlled fleet: add exclusive device reservations and concurrent QA tests.
3. Multiple provider hosts: introduce a central control plane and worker heartbeat.
4. Mixed physical/emulator capacity: use emulators for repeatable baseline tests, physical devices for hardware-specific validation.
5. Multi-host production lab: shared transactional database, access control, quotas, monitoring, backups, and incident runbooks.

## Container and Kubernetes references
- Agoda Android Farm (historical/archived reference): https://github.com/agoda-com/android-farm
- Kubernetes documentation: https://kubernetes.io/docs/
- Docker documentation: https://docs.docker.com/

Kubernetes can orchestrate API, queue, and worker services, but physical USB devices still require careful host/device access and scheduling. Do not assume a USB-connected device behaves like a stateless container.

## Metrics
- Connected / available / reserved / quarantined device counts.
- Device disconnect and reconnect rates.
- Queue depth and queue wait time.
- Task success/failure/timeout rates.
- Test duration percentiles.
- Worker heartbeat age.
- Host CPU, memory, disk, network, and temperature.
- Artifact upload failures and storage growth.

## Monitoring references
- Prometheus: https://prometheus.io/docs/
- Grafana: https://grafana.com/docs/
- Alertmanager: https://prometheus.io/docs/alerting/latest/alertmanager/

## Resilience
Use bounded retries, backoff, idempotent task claims, health-based quarantine, backups, and tested recovery procedures. Avoid automatic destructive recovery actions.
