"""WebSocket session manager and event emitter."""
from __future__ import annotations

import asyncio
import json
from datetime import datetime
from typing import Any

from fastapi import WebSocket


class ConnectionManager:
    def __init__(self):
        self._connections: dict[str, WebSocket] = {}

    async def connect(self, session_id: str, ws: WebSocket):
        await ws.accept()
        self._connections[session_id] = ws
        await self.emit(session_id, "connected", {
            "message": f"세션 {session_id} 연결 완료"
        })

    def disconnect(self, session_id: str):
        self._connections.pop(session_id, None)

    async def emit(self, session_id: str, event_type: str, data: dict):
        ws = self._connections.get(session_id)
        if ws:
            payload = {
                "type": event_type,
                "session_id": session_id,
                "timestamp": datetime.utcnow().isoformat() + "Z",
                "data": data,
            }
            try:
                await ws.send_text(json.dumps(payload, ensure_ascii=False))
            except Exception:
                self.disconnect(session_id)

    def make_emit_fn(self, session_id: str):
        """Return a thread-safe synchronous emit function for background threads."""
        loop = asyncio.get_event_loop()

        def emit_sync(event_type: str, data: dict):
            asyncio.run_coroutine_threadsafe(
                self.emit(session_id, event_type, data), loop
            )

        return emit_sync

    async def handle_ping(self, session_id: str):
        await self.emit(session_id, "pong", {
            "timestamp": datetime.utcnow().isoformat() + "Z"
        })


manager = ConnectionManager()
