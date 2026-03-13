# Task Queue System

The system uses a queue to distribute tasks across multiple worker nodes.

## Queue Options

Redis
RabbitMQ
Kafka

## Task Format

{
  "task": "tap",
  "device": "device_id",
  "coordinates": [500,600]
}



Task Queue System — Patterns for reliability & scale
Options

RabbitMQ — robust work queues, acknowledgements, routing, per-worker fairness. Good for ordered work distribution.

Redis (lists/streams) — simple, fast; many Python job frameworks (RQ, TaskTiger). TaskTiger is a Redis-based task queue with batching support.

Kafka — if you need very high throughput and event sourcing.

Recommended flow

Master pushes task messages (task_id, params, priority) into queue.

Worker claims task, ACKs after successful completion. If worker crashes, message requeues.

Use a dead-letter queue for repeated failures.

Message format (JSON)
{
  "task_id":"TSK-0001",
  "action":"tap",
  "params":{"x":540,"y":1200},
  "priority":50,
  "created_at":"2025-03-13T10:00:00Z"
}
Operational tips

Keep tasks small and idempotent.

Use per-worker concurrency limits (threads/processes) to avoid overloading USB / ADB.

Monitor queue length and add workers as needed.

References: RabbitMQ work queues tutorials, TaskTiger (Redis queue) examples.