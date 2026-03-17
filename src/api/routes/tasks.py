"""
PhoneFarming - Task Routes (T053)

REST endpoints for task management.
"""

from __future__ import annotations

import logging
from typing import Optional

from fastapi import APIRouter, HTTPException, Query

from src.api.schemas import (
    TaskCreateRequest,
    TaskResponse,
    TaskListResponse,
    TaskBatchRequest,
    TaskBatchResponse,
    QueueStatsResponse,
)
from src.queue.task_models import Task, TaskPriority

router = APIRouter()
logger = logging.getLogger(__name__)


def _task_to_response(task: Task) -> TaskResponse:
    return TaskResponse(
        task_id=task.task_id,
        name=task.name,
        status=task.status.value,
        priority=task.priority.value,
        assigned_device=task.assigned_device,
        assigned_worker=task.assigned_worker,
        created_at=task.created_at,
        started_at=task.started_at,
        completed_at=task.completed_at,
        duration=task.duration,
        retry_count=task.retry_count,
        last_error=task.last_error,
        tags=task.tags,
    )


@router.post("/", response_model=TaskResponse, status_code=201)
async def create_task(req: TaskCreateRequest):
    """Create and enqueue a new task."""
    from src.api.dependencies import get_task_queue

    queue = get_task_queue()

    task = Task(
        name=req.name,
        script_path=req.script_path,
        package=req.package,
        priority=TaskPriority(req.priority),
        payload=req.payload,
        timeout=req.timeout,
        max_retries=req.max_retries,
        tags=req.tags,
    )

    queue.enqueue(task)
    logger.info("Created task %s: %s", task.task_id, task.name)

    return _task_to_response(task)


@router.post("/batch", response_model=TaskBatchResponse, status_code=201)
async def create_batch(req: TaskBatchRequest):
    """Enqueue multiple tasks at once."""
    from src.api.dependencies import get_task_queue

    queue = get_task_queue()
    ids = []

    for t in req.tasks:
        task = Task(
            name=t.name,
            script_path=t.script_path,
            package=t.package,
            priority=TaskPriority(t.priority),
            payload=t.payload,
            timeout=t.timeout,
            max_retries=t.max_retries,
            tags=t.tags,
        )
        queue.enqueue(task)
        ids.append(task.task_id)

    return TaskBatchResponse(task_ids=ids, count=len(ids))


@router.get("/", response_model=TaskListResponse)
async def list_tasks(
    status: Optional[str] = Query(None, description="Filter by status"),
    limit: int = Query(100, ge=1, le=1000),
):
    """List tasks, optionally filtered by status."""
    from src.api.dependencies import get_task_queue

    queue = get_task_queue()

    if status == "pending":
        tasks = queue.list_pending()
    elif status == "running":
        tasks = queue.list_running()
    elif status == "completed":
        tasks = queue.list_completed()
    elif status == "failed":
        tasks = queue.list_failed()
    else:
        tasks = queue.list_all()

    tasks = tasks[:limit]

    return TaskListResponse(
        tasks=[_task_to_response(t) for t in tasks],
        total=len(tasks),
    )


@router.get("/stats", response_model=QueueStatsResponse)
async def queue_stats():
    """Get queue statistics."""
    from src.api.dependencies import get_task_queue

    queue = get_task_queue()
    stats = queue.stats()

    return QueueStatsResponse(**stats)


@router.get("/{task_id}", response_model=TaskResponse)
async def get_task(task_id: str):
    """Get a specific task by ID."""
    from src.api.dependencies import get_task_queue

    queue = get_task_queue()
    task = queue.get(task_id)

    if task is None:
        raise HTTPException(status_code=404, detail=f"Task not found: {task_id}")

    return _task_to_response(task)


@router.post("/{task_id}/cancel")
async def cancel_task(task_id: str):
    """Cancel a task."""
    from src.api.dependencies import get_task_queue

    queue = get_task_queue()

    try:
        queue.cancel(task_id)
        return {"status": "cancelled", "task_id": task_id}
    except Exception as exc:
        raise HTTPException(status_code=404, detail=str(exc))


@router.delete("/{task_id}")
async def delete_task(task_id: str):
    """Delete a task from queue history/storage."""
    from src.api.dependencies import get_task_queue

    queue = get_task_queue()

    try:
        queue.delete(task_id)
        return {"status": "deleted", "task_id": task_id}
    except Exception as exc:
        detail = str(exc)
        status_code = 400 if "running task" in detail.lower() else 404
        raise HTTPException(status_code=status_code, detail=detail)
