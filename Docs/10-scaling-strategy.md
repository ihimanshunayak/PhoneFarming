# Scaling Strategy

Large device farms distribute load across multiple nodes.

Example

Master Server
    │
Worker Node 1 -> 50 devices
Worker Node 2 -> 50 devices
Worker Node 3 -> 50 devices



Scaling Strategy — From 5 devices → thousands
Reality check

Single host USB practical limit: in theory 127 devices per host bus, but real limits (endpoints, power, bandwidth) means far fewer stable devices per host (commonly 50–150 depending on hardware). Use multiple host controllers / worker machines.

Horizontal scaling pattern

Build many Worker Nodes; each worker manages a device rack (50–150 devices).

Master only schedules tasks; workers contain the ADB connections.

Cloud / Kubernetes approach

Emulators run as pods (Docker images) — use Kubernetes operator to manage emulators & providers (android-farm operator). Good when you need many emulated devices.

Example sizing

1 worker node → 100 devices

10 worker nodes → 1000 devices
(each worker node can be a physical PC with multiple USB host controllers or a VM + local device connection)

Orchestration

Use autoscaling for emulator pods; for physical devices add physical worker hosts manually.

References: USB practical limits; agoda android-farm; android-farm-operator.


