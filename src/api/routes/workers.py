"""
PhoneFarming - Worker Routes (T054)

REST endpoints for worker pool management.
"""

from __future__ import annotations

import logging

from fastapi import APIRouter, HTTPException

from src.api.schemas import WorkerResponse, WorkerPoolResponse

router = APIRouter()
logger = logging.getLogger(__name__)


@router.get("/", response_model=WorkerPoolResponse)
async def pool_status():
    """Get worker pool status."""
    from src.api.dependencies import get_worker_pool

    pool = get_worker_pool()
    return WorkerPoolResponse(**pool.get_status())


@router.post("/{serial}/add")
async def add_worker(serial: str):
    """Add a worker for a device."""
    from src.api.dependencies import get_worker_pool

    pool = get_worker_pool()

    try:
        worker = pool.add_worker(serial)
        return {"status": "added", "worker_id": worker.worker_id, "device": serial}
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.delete("/{serial}")
async def remove_worker(serial: str):
    """Remove a worker from the pool."""
    from src.api.dependencies import get_worker_pool

    pool = get_worker_pool()
    pool.remove_worker(serial)
    return {"status": "removed", "device": serial}


@router.get("/{serial}", response_model=WorkerResponse)
async def worker_status(serial: str):
    """Get status of a specific worker."""
    from src.api.dependencies import get_worker_pool

    pool = get_worker_pool()
    worker = pool.get_worker(serial)

    if worker is None:
        raise HTTPException(status_code=404, detail=f"No worker for device: {serial}")

    status = worker.get_status()
    return WorkerResponse(
        worker_id=status["worker_id"],
        device_serial=status["device_serial"],
        state=status["state"],
        current_task=status["current_task"],
        stats=status["stats"],
    )


@router.post("/start")
async def start_pool():
    """Start the worker pool consumer loop."""
    from src.api.dependencies import get_worker_pool, get_task_queue

    pool = get_worker_pool()
    queue = get_task_queue()

    pool.start(queue)
    return {"status": "started", "workers": pool.worker_count}


@router.post("/stop")
async def stop_pool():
    """Stop the worker pool."""
    from src.api.dependencies import get_worker_pool

    pool = get_worker_pool()
    pool.stop()
    return {"status": "stopped"}
