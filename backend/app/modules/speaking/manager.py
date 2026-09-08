from uuid import UUID
from fastapi import WebSocket

class ConnectionManager:
    def __init__(self):
        self.connections.dict[UUID, WebSocket] = {}

    async def connect(
            self,
            user_id: UUID,
            websocket: WebSocket,
    ):
        await websocket.accept()
        self.connections[user_id] = websocket

    def disconnect(
            self,
            user_id: UUID,
    ):
        self.connections.pop(user_id, None)

    async def send_to_user(
            self,
            user_id:UUID,
            message:dict
    ):
        WebSocket = self.connections.get(user_id)

        if WebSocket is None:
            return
        try:
            await WebSocket.send_json(message)
        except Exception:
            self.disconnect(user_id)
manager = ConnectionManager()