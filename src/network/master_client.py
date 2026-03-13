"""
PhoneFarming - Worker Node Communication (T060-T062)

HTTP client for worker nodes to communicate with master controller.
Heartbeat, task polling, result reporting.
"""

from __future__ import annotations

import logging
import threading
import time
from typing import Any, Optional

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

logger = logging.getLogger(__name__)


class MasterClient:
    """
    HTTP client used by worker nodes to communicate with the master controller.

    Usage:
        client = MasterClient("http://master:8000", api_key="pf_abc123...")
        client.start_heartbeat(device_serial="R5CT1234XYZ")
        task = client.poll_task("R5CT1234XYZ")
        client.report_result(task_id, success=True)
    """

    def __init__(
        self,
        master_url: str,
        api_key: str = "",
        timeout: float = 10.0,
    ):
        self._base_url = master_url.rstrip("/")
        self._timeout = timeout
        self._heartbeat_thread: Optional[threading.Thread] = None
        self._heartbeat_running = False

        # Session with retry
        self._session = requests.Session()
        retry = Retry(total=3, backoff_factor=0.5, status_forcelist=[500, 502, 503])
        self._session.mount("http://", HTTPAdapter(max_retries=retry))
        self._session.mount("https://", HTTPAdapter(max_retries=retry))

        if api_key:
            self._session.headers["X-API-Key"] = api_key

    # ── API calls ──────────────────────────────────────────────

    def register_device(self, serial: str) -> dict:
        """Register this worker's device with the master."""
        return self._post(f"/api/v1/workers/{serial}/add")

    def poll_task(self, device_serial: str) -> Optional[dict]:
        """Poll the master for an available task.

        Returns:
            Task dict or None if no tasks available.
        """
        try:
            data = self._get(f"/api/v1/tasks", params={"status": "pending", "limit": 1})
            tasks = data.get("tasks", [])
            return tasks[0] if tasks else None
        except Exception as exc:
            logger.warning("Poll failed: %s", exc)
            return None

    def report_result(
        self,
        task_id: str,
        success: bool,
        error: str = "",
        duration: float = 0.0,
    ) -> dict:
        """Report task execution result to master.

        Args:
            task_id: Task ID.
            success: Whether the task succeeded.
            error: Error message (if failed).
            duration: Execution duration in seconds.
        """
        endpoint = f"/api/v1/tasks/{task_id}/{'complete' if success else 'fail'}"
        return self._post(endpoint, json={
            "success": success,
            "error": error,
            "duration": duration,
        })

    def report_health(self, serial: str, health_data: dict) -> dict:
        """Report device health to master."""
        return self._post(f"/api/v1/devices/{serial}/health", json=health_data)

    # ── Heartbeat ──────────────────────────────────────────────

    def start_heartbeat(
        self,
        device_serial: str,
        interval: float = 30.0,
    ) -> None:
        """Start a background heartbeat to the master.

        Args:
            device_serial: This worker's device serial.
            interval: Heartbeat interval in seconds.
        """
        if self._heartbeat_running:
            return

        self._heartbeat_running = True
        self._heartbeat_thread = threading.Thread(
            target=self._heartbeat_loop,
            args=(device_serial, interval),
            name="MasterHeartbeat",
            daemon=True,
        )
        self._heartbeat_thread.start()
        logger.info("Heartbeat started (interval=%.0fs)", interval)

    def stop_heartbeat(self) -> None:
        """Stop the heartbeat thread."""
        self._heartbeat_running = False
        if self._heartbeat_thread:
            self._heartbeat_thread.join(timeout=5)

    def _heartbeat_loop(self, serial: str, interval: float) -> None:
        while self._heartbeat_running:
            try:
                self._post("/api/v1/system/health", json={
                    "worker_serial": serial,
                    "timestamp": time.time(),
                })
            except Exception as exc:
                logger.warning("Heartbeat failed: %s", exc)
            time.sleep(interval)

    # ── Internal HTTP helpers ──────────────────────────────────

    def _get(self, path: str, params: Optional[dict] = None) -> dict:
        url = f"{self._base_url}{path}"
        resp = self._session.get(url, params=params, timeout=self._timeout)
        resp.raise_for_status()
        return resp.json()

    def _post(self, path: str, json: Optional[dict] = None) -> dict:
        url = f"{self._base_url}{path}"
        resp = self._session.post(url, json=json or {}, timeout=self._timeout)
        resp.raise_for_status()
        return resp.json()

    def close(self) -> None:
        """Close the HTTP session."""
        self.stop_heartbeat()
        self._session.close()
