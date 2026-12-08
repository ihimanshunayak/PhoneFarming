# 05 — Queues, Scheduling, and Device Allocation

## Task lifecycle

A test task should have an explicit lifecycle, for example:

```text
DRAFT -> QUEUED -> RESERVED -> RUNNING -> SUCCEEDED
                                  |----> FAILED
                                  |----> CANCELLED
                                  |----> TIMED_OUT
```

Use a documented state machine. Reject invalid transitions and record every transition with timestamp and reason.

## Scheduling concepts
- Eligibility: Android version, device model, ABI, screen size, installed test prerequisites.
- Reservation: exclusive lease for a bounded test session.
- Lease heartbeat: worker periodically proves it still owns the device.
- Expiry: recover abandoned reservations after worker failure.
- Retry policy: retry infrastructure failures selectively; do not blindly retry deterministic test failures.
- Idempotency: a repeated dispatch should not accidentally run a non-repeatable operation twice.
- Fairness: avoid one project or queue monopolizing all test devices.

## CSV versus runtime queue

CSV can be a good human-editable import/export format and initial inventory/task definition format. It is not a robust concurrent runtime queue once multiple workers update status at the same time.

Recommended migration-friendly approach:
1. Keep documented CSV schemas for operator editing and import/export.
2. Validate CSV input before accepting tasks.
3. Load accepted tasks into a transactional runtime store (SQLite is suitable for a single-host prototype).
4. Ensure only one worker can claim a task/device lease at a time.
5. Export current state back to CSV for review and backup.
6. Move to PostgreSQL or another shared database when multiple hosts/services require concurrent coordination.

## Example task CSV fields

```csv
task_id,device_id,test_suite,priority,status,created_at,timeout_seconds
qa-0001,device-serial-01,smoke_android,10,queued,2026-01-01T09:00:00Z,600
```

Use stable IDs. Never rely on CSV row number to identify a task or a phone.

## Reliability and observability
Track queue wait time, execution duration, retry count, lease expiry, device allocation failures, and terminal result. Provide cancellation and stale-task recovery.

## References
- Celery task queue concepts: https://docs.celeryq.dev/en/stable/
- RQ documentation: https://python-rq.org/
- PostgreSQL: https://www.postgresql.org/docs/
- SQLite transactions: https://www.sqlite.org/lang_transaction.html
- DeviceFarmer: https://github.com/DeviceFarmer/stf
