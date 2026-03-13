"""
Tests for src.api — FastAPI application, routes, schemas.
"""

import pytest
from unittest.mock import patch, MagicMock, AsyncMock
from dataclasses import dataclass

# Must patch load_config before importing any API modules
@dataclass
class _MockCfg:
    adb_host: str = "127.0.0.1"
    adb_port: int = 5037
    api_host: str = "0.0.0.0"
    api_port: int = 8000
    jwt_secret: str = "test-secret"


@pytest.fixture(autouse=True)
def _patch_api_config():
    """Patch config + dependencies for all API tests."""
    with patch("src.core.config.load_config", return_value=_MockCfg()), \
         patch("src.api.app.load_config", return_value=_MockCfg()):
        yield


from fastapi.testclient import TestClient
from src.api.app import create_app
from src.api.schemas import (
    TaskCreateRequest,
    TaskResponse,
    DeviceResponse,
    DeviceListResponse,
    QueueStatsResponse,
)
from src.queue.task_models import Task, TaskPriority, TaskStatus
from src.queue.task_queue import InMemoryTaskQueue


@pytest.fixture
def test_client():
    """Create a TestClient for the FastAPI app."""
    app = create_app()
    return TestClient(app)


@pytest.fixture
def api_queue():
    """Provide a fresh queue and patch dependencies to use it."""
    queue = InMemoryTaskQueue()
    with patch("src.api.routes.tasks.get_task_queue", return_value=queue):
        yield queue


class TestHealthEndpoint:
    """GET /health."""

    def test_health_ok(self, test_client):
        resp = test_client.get("/health")
        assert resp.status_code == 200
        data = resp.json()
        assert data["status"] == "ok"
        assert data["service"] == "PhoneFarming"


class TestTaskSchemas:
    """Pydantic schemas validation."""

    def test_task_create_request_valid(self):
        req = TaskCreateRequest(name="Login Task", priority=1, timeout=60)
        assert req.name == "Login Task"
        assert req.priority == 1

    def test_task_create_request_defaults(self):
        req = TaskCreateRequest(name="Minimal")
        assert req.priority == 2
        assert req.timeout == 300.0
        assert req.max_retries == 2
        assert req.tags == []

    def test_task_response_model(self):
        resp = TaskResponse(
            task_id="TSK-001",
            name="Test",
            status="pending",
            priority=2,
            created_at=1000.0,
        )
        assert resp.task_id == "TSK-001"
        assert resp.status == "pending"


class TestTaskRoutes:
    """POST /api/v1/tasks/ endpoint."""

    def test_create_task(self, test_client, api_queue):
        resp = test_client.post("/api/v1/tasks/", json={
            "name": "Test Task",
            "priority": 1,
            "package": "com.test.app",
        })
        assert resp.status_code == 201
        data = resp.json()
        assert data["name"] == "Test Task"
        assert data["priority"] == 1
        assert data["status"] == "queued"
        assert data["task_id"].startswith("TSK-")
        assert api_queue.total == 1

    def test_create_task_defaults(self, test_client, api_queue):
        resp = test_client.post("/api/v1/tasks/", json={
            "name": "Default Task",
        })
        assert resp.status_code == 201
        data = resp.json()
        assert data["priority"] == 2

    def test_create_task_missing_name(self, test_client, api_queue):
        resp = test_client.post("/api/v1/tasks/", json={})
        assert resp.status_code == 422  # Validation error


class TestQueueStatsSchema:
    """QueueStatsResponse schema."""

    def test_schema(self):
        stats = QueueStatsResponse(
            total=10,
            queue_size=5,
            by_status={"queued": 5, "completed": 5},
            total_enqueued=10,
        )
        assert stats.total == 10
        assert stats.queue_size == 5


class TestDeviceSchemas:
    """Device schemas."""

    def test_device_response(self):
        d = DeviceResponse(serial="R5CT1234", state="device")
        assert d.serial == "R5CT1234"
        assert d.model == ""

    def test_device_list_response(self):
        dl = DeviceListResponse(
            devices=[DeviceResponse(serial="D1", state="device")],
            total=1,
        )
        assert dl.total == 1
        assert len(dl.devices) == 1
