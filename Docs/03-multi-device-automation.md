# Multi Device Automation

## Objective

Execute automation tasks simultaneously across multiple Android devices.

## Strategy

1. detect devices
2. create worker pool
3. assign tasks
4. execute commands

## Worker Model

Each worker handles a single device.

Example architecture

ThreadPoolExecutor
  Worker 1 -> device1
  Worker 2 -> device2
  Worker 3 -> device3

## Execution Flow

task created
↓
queued
↓
worker picks task
↓
adb command executed
↓
result returned



Goal

Execute the same or different tasks concurrently across multiple devices; maintain reliability and observability.

Execution Models

Worker-per-device — one thread/process manages one device (simple, predictable).

Thread-pool per worker — use thread pool or asyncio per worker node for N devices.

Process pool + queue — heavy tasks (image processing) offloaded to processes.

Minimal Python pattern (concept)
from concurrent.futures import ThreadPoolExecutor
def run_on_device(serial, task):
    subprocess.call(["adb","-s",serial,"shell", task])

with ThreadPoolExecutor(max_workers=50) as ex:
    for serial in devices:
        ex.submit(run_on_device, serial, "input tap 500 600")
Recommendations

Limit concurrent ADB commands per host (avoid saturating USB bus).

Use local per-worker queues so central queue only hands out tasks to workers, not individual devices.

Add heartbeats and task timeouts to detect hung workers.

Libraries & examples

usefuladbplus provides higher-level helpers for screenshot + UI dump + template matching.

mergebot demonstrates using OpenCV + ADB for visual automation patterns (good learning sample).

References: usefuladbplus, mergebot.