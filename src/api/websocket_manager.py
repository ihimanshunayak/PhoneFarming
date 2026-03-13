"""
PhoneFarming - WebSocket Connection Manager (T050)

Manages WebSocket connections, channels, and broadcasts.
"""

from __future__ import annotations

import json
import logging
from typing import Any

from fastapi import WebSocket

logger = logging.getLogger(__name__)


class ConnectionManager:
    """
    Manages WebSocket connections for real-time updates.

    Features:
        - Track active connections
        - Channel-based subscriptions
        - Broadcast to all or specific channels
    """

    def __init__(self):
        self._connections: list[WebSocket] = []
        self._subscriptions: dict[str, list[WebSocket]] = {}

    async def connect(self, websocket: WebSocket) -> None:
        """Accept and register a new WebSocket connection."""
        await websocket.accept()
        self._connections.append(websocket)
        # Auto-subscribe to 'all' channel
        self.subscribe(websocket, "all")
        logger.info("WebSocket connected (total=%d)", len(self._connections))

    def disconnect(self, websocket: WebSocket) -> None:
        """Remove a WebSocket connection."""
        if websocket in self._connections:
            self._connections.remove(websocket)

        # Remove from all subscriptions
        for channel, subs in self._subscriptions.items():
            if websocket in subs:
                subs.remove(websocket)

        logger.info("WebSocket disconnected (total=%d)", len(self._connections))

    def subscribe(self, websocket: WebSocket, channel: str) -> None:
        """Subscribe a connection to a channel."""
        if channel not in self._subscriptions:
            self._subscriptions[channel] = []
        if websocket not in self._subscriptions[channel]:
            self._subscriptions[channel].append(websocket)

    def unsubscribe(self, websocket: WebSocket, channel: str) -> None:
        """Unsubscribe a connection from a channel."""
        if channel in self._subscriptions:
            subs = self._subscriptions[channel]
            if websocket in subs:
                subs.remove(websocket)

    # ── Broadcasting ───────────────────────────────────────────

    async def broadcast(self, message: dict, channel: str = "all") -> None:
        """Send a message to all connections in a channel.

        Args:
            message: JSON-serializable dict.
            channel: Target channel (default "all").
        """
        subscribers = self._subscriptions.get(channel, [])
        disconnected = []

        for ws in subscribers:
            try:
                await ws.send_json(message)
            except Exception:
                disconnected.append(ws)

        # Clean up dead connections
        for ws in disconnected:
            self.disconnect(ws)

    async def broadcast_all(self, message: dict) -> None:
        """Send message to ALL connected clients."""
        disconnected = []
        for ws in self._connections:
            try:
                await ws.send_json(message)
            except Exception:
                disconnected.append(ws)

        for ws in disconnected:
            self.disconnect(ws)

    async def send_to(self, websocket: WebSocket, message: dict) -> None:
        """Send a message to a specific connection."""
        try:
            await websocket.send_json(message)
        except Exception:
            self.disconnect(websocket)

    # ── Event Helpers ──────────────────────────────────────────

    async def emit_event(
        self,
        event: str,
        data: Any = None,
        channel: str = "all",
    ) -> None:
        """Emit a structured event to a channel.

        Args:
            event: Event name (e.g., "device.connected", "task.completed").
            data: Event payload.
            channel: Target channel.
        """
        message = {
            "type": "event",
            "event": event,
            "data": data,
        }
        await self.broadcast(message, channel)

    # ── Status ─────────────────────────────────────────────────

    @property
    def connection_count(self) -> int:
        return len(self._connections)

    @property
    def channels(self) -> list[str]:
        return list(self._subscriptions.keys())

    def get_stats(self) -> dict:
        return {
            "connections": len(self._connections),
            "channels": {
                ch: len(subs) for ch, subs in self._subscriptions.items()
            },
        }
