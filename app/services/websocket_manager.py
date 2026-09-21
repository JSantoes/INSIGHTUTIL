from fastapi import WebSocket


class WebSocketManager:
    def __init__(self):
        self.connections: dict[int, WebSocket] = {}

    async def connect(self, id_host: int, websocket: WebSocket):
        conexao_anterior = self.connections.get(id_host)
        if conexao_anterior:
            try:
                await conexao_anterior.close()
            except Exception:
                pass
        await websocket.accept()
        self.connections[id_host] = websocket

    def disconnect(self, id_host: int):
        self.connections.pop(id_host, None)


manager = WebSocketManager()