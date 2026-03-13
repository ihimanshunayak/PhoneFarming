"""
PhoneFarming - Test Configuration & Shared Fixtures

Provides reusable fixtures for all test modules.
"""

import os
import sys
import time
import json
import pytest
import tempfile
from pathlib import Path
from unittest.mock import MagicMock, patch, PropertyMock
from dataclasses import dataclass

# Ensure project root is importable
PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))


# ── Mock config to avoid dotenv / directory side-effects ───────


@dataclass
class MockConfig:
    """Mock config object matching what load_config() returns."""
    adb_path: str = "adb"
    adb_host: str = "127.0.0.1"
    adb_port: int = 5037
    adb_default_timeout: int = 30
    api_host: str = "0.0.0.0"
    api_port: int = 8000
    api_debug: bool = True
    jwt_secret: str = "test-secret-key-for-testing"
    jwt_algorithm: str = "HS256"
    jwt_access_token_expire_minutes: int = 60
    max_workers: int = 10
    worker_heartbeat_interval: int = 30
    task_timeout: int = 120
    template_match_threshold: float = 0.85
    tesseract_cmd: str = "tesseract"
    log_level: str = "DEBUG"


@pytest.fixture
def mock_config():
    """Provide a MockConfig instance."""
    return MockConfig()


@pytest.fixture
def patch_load_config():
    """Patch load_config everywhere it's imported."""
    cfg = MockConfig()
    with patch("src.core.config.load_config", return_value=cfg):
        yield cfg


# ── Task fixtures ──────────────────────────────────────────────

@pytest.fixture
def sample_task():
    """Create a fresh Task with known defaults."""
    from src.queue.task_models import Task, TaskPriority
    return Task(
        task_id="TSK-test0001",
        name="Test Login",
        description="Test task for unit testing",
        script_path="scripts/login.json",
        package="com.example.app",
        priority=TaskPriority.NORMAL,
        timeout=60.0,
        max_retries=2,
        tags=["test", "login"],
    )


@pytest.fixture
def high_priority_task():
    """Create a HIGH priority task."""
    from src.queue.task_models import Task, TaskPriority
    return Task(
        task_id="TSK-high0001",
        name="Critical Task",
        priority=TaskPriority.CRITICAL,
        timeout=30.0,
    )


@pytest.fixture
def low_priority_task():
    """Create a LOW priority task."""
    from src.queue.task_models import Task, TaskPriority
    return Task(
        task_id="TSK-low00001",
        name="Background Task",
        priority=TaskPriority.BACKGROUND,
        timeout=600.0,
    )


# ── Queue fixture ──────────────────────────────────────────────

@pytest.fixture
def task_queue():
    """Create a fresh InMemoryTaskQueue."""
    from src.queue.task_queue import InMemoryTaskQueue
    return InMemoryTaskQueue()


# ── Device state fixtures ─────────────────────────────────────

@pytest.fixture
def device_state_machine():
    """Create a DeviceStateMachine in AVAILABLE state."""
    from src.device_manager.device_state import DeviceStateMachine, DeviceState
    return DeviceStateMachine("TEST-DEVICE-001", DeviceState.AVAILABLE)


@pytest.fixture
def device_state_manager():
    """Create a DeviceStateManager with two pre-registered devices."""
    from src.device_manager.device_state import DeviceStateManager
    mgr = DeviceStateManager()
    mgr.register("DEVICE-A")
    mgr.register("DEVICE-B")
    return mgr


# ── Metrics fixture ───────────────────────────────────────────

@pytest.fixture
def metrics_collector():
    """Create a fresh MetricsCollector."""
    from src.monitoring.metrics import MetricsCollector
    return MetricsCollector(max_history=100)


# ── Alert fixture ─────────────────────────────────────────────

@pytest.fixture
def alert_manager():
    """Create a fresh AlertManager."""
    from src.monitoring.alerts import AlertManager
    return AlertManager()


# ── Temp directory fixture ────────────────────────────────────

@pytest.fixture
def tmp_reports_dir(tmp_path):
    """Provide a temp directory for task reports."""
    reports_dir = tmp_path / "reports"
    reports_dir.mkdir()
    return str(reports_dir)


# ── Mock ADB Client ──────────────────────────────────────────

@pytest.fixture
def mock_adb_client():
    """Create a mock AdbClient with common methods stubbed."""
    mock = MagicMock()
    mock.serial = "MOCK-DEVICE-001"
    mock._adb = "adb"
    mock._timeout = 30

    # Default return for execute
    mock_result = MagicMock()
    mock_result.stdout = ""
    mock_result.stderr = ""
    mock_result.returncode = 0
    mock_result.success = True
    mock_result.output = ""
    mock.execute.return_value = mock_result
    mock.shell.return_value = mock_result

    return mock
