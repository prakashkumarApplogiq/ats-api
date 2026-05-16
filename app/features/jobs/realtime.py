from __future__ import annotations

import asyncio
from collections import defaultdict

from fastapi import WebSocket


class BoardWebSocketHub:
    def __init__(self):
        self._connections: dict[str, set[WebSocket]] = defaultdict(set)
        self._lock = asyncio.Lock()

    async def connect(self, job_id: str, websocket: WebSocket):
        await websocket.accept()
        async with self._lock:
            self._connections[job_id].add(websocket)

    async def disconnect(self, job_id: str, websocket: WebSocket):
        async with self._lock:
            clients = self._connections.get(job_id)
            if not clients:
                return
            clients.discard(websocket)
            if not clients:
                self._connections.pop(job_id, None)

    async def broadcast(self, job_id: str, payload: dict):
        async with self._lock:
            sockets = list(self._connections.get(job_id, set()))
        dead: list[WebSocket] = []
        for socket in sockets:
            try:
                await socket.send_json(payload)
            except Exception:
                dead.append(socket)
        if dead:
            async with self._lock:
                clients = self._connections.get(job_id)
                if not clients:
                    return
                for socket in dead:
                    clients.discard(socket)
                if not clients:
                    self._connections.pop(job_id, None)

    def broadcast_sync(self, job_id: str, payload: dict):
        try:
            loop = asyncio.get_running_loop()
            loop.create_task(self.broadcast(job_id, payload))
        except RuntimeError:
            asyncio.run(self.broadcast(job_id, payload))


board_ws_hub = BoardWebSocketHub()
