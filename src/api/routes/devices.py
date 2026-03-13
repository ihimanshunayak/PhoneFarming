"""
PhoneFarming - Device Routes (T052)

REST endpoints for device management.
"""

from __future__ import annotations

import logging
from typing import Optional

from fastapi import APIRouter, HTTPException, Query

from src.api.schemas import (
    DeviceResponse,
    DeviceListResponse,
    DeviceConnectRequest,
    DeviceHealthResponse,
)

router = APIRouter()
logger = logging.getLogger(__name__)


@router.get("/", response_model=DeviceListResponse)
async def list_devices():
    """List all connected Android devices."""
    from src.api.dependencies import get_device_discovery

    discovery = get_device_discovery()
    devices = discovery.scan()

    return DeviceListResponse(
        devices=[
            DeviceResponse(
                serial=d.serial,
                state=d.state,
                model=d.model,
                product=d.product,
                transport_id=d.transport_id,
            )
            for d in devices
        ],
        total=len(devices),
    )


@router.get("/{serial}", response_model=DeviceResponse)
async def get_device(serial: str):
    """Get info for a specific device."""
    from src.api.dependencies import get_device_discovery

    discovery = get_device_discovery()
    devices = discovery.scan()

    for d in devices:
        if d.serial == serial:
            return DeviceResponse(
                serial=d.serial,
                state=d.state,
                model=d.model,
                product=d.product,
                transport_id=d.transport_id,
            )

    raise HTTPException(status_code=404, detail=f"Device not found: {serial}")


@router.post("/connect")
async def connect_device(req: DeviceConnectRequest):
    """Connect to a device over TCP/IP."""
    from src.api.dependencies import get_device_discovery

    discovery = get_device_discovery()
    address = f"{req.host}:{req.port}"

    success = discovery.connect_tcp_device(req.host, req.port)
    if success:
        return {"status": "connected", "address": address}

    raise HTTPException(status_code=400, detail=f"Failed to connect to {address}")


@router.post("/{serial}/disconnect")
async def disconnect_device(serial: str):
    """Disconnect a TCP device."""
    from src.api.dependencies import get_device_discovery

    discovery = get_device_discovery()
    success = discovery.disconnect_tcp_device(serial)

    if success:
        return {"status": "disconnected", "serial": serial}

    raise HTTPException(status_code=400, detail=f"Failed to disconnect {serial}")


@router.get("/{serial}/health", response_model=DeviceHealthResponse)
async def device_health(serial: str):
    """Check device health."""
    from src.api.dependencies import get_health_checker

    checker = get_health_checker()
    report = checker.check_device(serial)

    return DeviceHealthResponse(
        serial=serial,
        is_online=report.is_online,
        battery_level=report.battery_level,
        battery_temperature=report.battery_temperature,
        screen_on=report.screen_on,
        current_app=report.current_app,
        is_healthy=report.is_healthy,
    )


@router.post("/{serial}/screenshot")
async def take_screenshot(serial: str):
    """Capture a screenshot from the device."""
    from src.adb.adb_client import AdbClient
    from src.adb.screenshot import Screenshot as ScreenshotCapture

    adb = AdbClient(serial=serial)
    capture = ScreenshotCapture(adb)
    path = capture.capture(f"screenshots/{serial}.png")

    return {"serial": serial, "screenshot": path}
