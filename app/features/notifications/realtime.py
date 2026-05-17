from __future__ import annotations

import asyncio
import uuid
from collections import defaultdict
from datetime import datetime

from fastapi import WebSocket

from app.features.notifications.models import Notification


def notification_payload(notification: Notification) -> dict:
    def iso(value: datetime | None) -> str | None:
        return value.isoformat() if value else None

    return {
        "fld_id": str(notification.fld_id),
        "fld_user_id": str(notification.fld_user_id),
        "fld_type": notification.fld_type,
        "fld_title": notification.fld_title,
        "fld_message": notification.fld_message,
        "fld_entity": notification.fld_entity,
        "fld_entity_id": notification.fld_entity_id,
        "fld_link": notification.fld_link,
        "fld_is_read": notification.fld_is_read,
        "fld_read_at": iso(notification.fld_read_at),
        "fld_created_at": iso(notification.fld_created_at),
    }


class NotificationWebSocketHub:
    def __init__(self) -> None:
        self._connections: dict[str, set[WebSocket]] = defaultdict(set)
        self._lock = asyncio.Lock()

    async def connect(self, user_id: uuid.UUID | str, websocket: WebSocket) -> None:
        key = str(user_id)
        await websocket.accept()
        async with self._lock:
            self._connections[key].add(websocket)

    async def disconnect(self, user_id: uuid.UUID | str, websocket: WebSocket) -> None:
        key = str(user_id)
        async with self._lock:
            sockets = self._connections.get(key)
            if not sockets:
                return
            sockets.discard(websocket)
            if not sockets:
                self._connections.pop(key, None)

    async def broadcast(self, user_id: uuid.UUID | str, payload: dict) -> None:
        key = str(user_id)
        async with self._lock:
            sockets = list(self._connections.get(key, set()))
        dead: list[WebSocket] = []
        for socket in sockets:
            try:
                await socket.send_json(payload)
            except Exception:
                dead.append(socket)
        if dead:
            async with self._lock:
                sockets = self._connections.get(key)
                if not sockets:
                    return
                for socket in dead:
                    sockets.discard(socket)
                if not sockets:
                    self._connections.pop(key, None)

    def broadcast_sync(self, user_id: uuid.UUID | str, payload: dict) -> None:
        try:
            loop = asyncio.get_running_loop()
            loop.create_task(self.broadcast(user_id, payload))
        except RuntimeError:
            asyncio.run(self.broadcast(user_id, payload))


notification_ws_hub = NotificationWebSocketHub()
