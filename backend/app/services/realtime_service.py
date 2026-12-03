from collections import defaultdict
import json
from typing import Dict, Set
from fastapi import WebSocket


class ConversationConnectionManager:
    """In-process WebSocket pub/sub for real-time chat & date-plan updates in local/Render deployments."""

    def __init__(self) -> None:
        self._rooms: Dict[str, Set[WebSocket]] = defaultdict(set)

    async def connect(self, conversation_id: str, websocket: WebSocket) -> None:
        await websocket.accept()
        self._rooms[conversation_id].add(websocket)

    def disconnect(self, conversation_id: str, websocket: WebSocket) -> None:
        self._rooms[conversation_id].discard(websocket)
        if not self._rooms[conversation_id]:
            self._rooms.pop(conversation_id, None)

    async def broadcast(self, conversation_id: str, event: dict) -> None:
        sockets = list(self._rooms.get(conversation_id, ()))
        if not sockets:
            return
        payload = json.dumps(event, default=str)
        dead: list[WebSocket] = []
        for ws in sockets:
            try:
                await ws.send_text(payload)
            except Exception:
                dead.append(ws)
        for ws in dead:
            self.disconnect(conversation_id, ws)


ws_manager = ConversationConnectionManager()
