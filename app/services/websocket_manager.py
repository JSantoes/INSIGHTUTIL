from datetime import datetime, timezone
from typing import Any

from fastapi import WebSocket


class WebSocketManager:
    def __init__(self):
        self.connections: dict[int, WebSocket] = {}
        self.metadata: dict[int, dict[str, Any]] = {}

    async def connect(self, id_host: int, websocket: WebSocket):
        conexao_anterior = self.connections.get(id_host)
        if conexao_anterior:
            try:
                await conexao_anterior.close()
            except Exception:
                pass
        await websocket.accept()
        agora = datetime.now(timezone.utc)
        self.connections[id_host] = websocket
        self.metadata[id_host] = {
            "connected_at": agora,
            "last_seen": agora,
            "ultimo_batch": {},
        }

    def update_batch(self, id_host: int, metricas: list[Any]):
        agora = datetime.now(timezone.utc)
        meta = self.metadata.get(id_host)
        if meta is None:
            meta = {
                "connected_at": agora,
                "last_seen": agora,
                "ultimo_batch": {},
            }
            self.metadata[id_host] = meta

        ultimo_batch = meta["ultimo_batch"]
        for item in metricas:
            tipo = getattr(item, "tipo_metrica", None)
            valor = getattr(item, "valor", None)
            if tipo is None and isinstance(item, dict):
                tipo = item.get("tipo_metrica")
                valor = item.get("valor")
            if tipo is None or valor is None:
                continue
            chave = tipo.value if hasattr(tipo, "value") else str(tipo)
            ultimo_batch[chave] = float(valor)

        meta["last_seen"] = agora

    def disconnect(self, id_host: int, websocket: WebSocket | None = None):
        atual = self.connections.get(id_host)
        if websocket is not None and atual is not None and atual is not websocket:
            return
        self.connections.pop(id_host, None)
        self.metadata.pop(id_host, None)

    def is_connected(self, id_host: int) -> bool:
        return id_host in self.connections

    def get_host_metadata(self, id_host: int) -> dict[str, Any] | None:
        if id_host not in self.connections:
            return None
        meta = self.metadata.get(id_host)
        if not meta:
            return None
        return {
            "ws_conectado": True,
            "connected_at": meta["connected_at"],
            "last_seen": meta["last_seen"],
            "ultimo_batch": dict(meta["ultimo_batch"]),
        }

    def get_active_snapshot(self) -> dict[int, dict[str, Any]]:
        snapshot: dict[int, dict[str, Any]] = {}
        for id_host in list(self.connections.keys()):
            meta = self.metadata.get(id_host)
            if not meta:
                continue
            snapshot[id_host] = {
                "ws_conectado": True,
                "connected_at": meta["connected_at"],
                "last_seen": meta["last_seen"],
                "ultimo_batch": dict(meta["ultimo_batch"]),
            }
        return snapshot


manager = WebSocketManager()
