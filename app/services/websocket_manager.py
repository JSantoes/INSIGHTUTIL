from datetime import datetime, timezone
from typing import Any

from fastapi import WebSocket


def _segundos_desde(
    ts: datetime | None,
    agora_utc: datetime,
    agora_local: datetime,
) -> float | None:
    if ts is None:
        return None
    if ts.tzinfo is not None:
        return max((agora_utc - ts.astimezone(timezone.utc)).total_seconds(), 0.0)
    return max((agora_local - ts).total_seconds(), 0.0)


class WebSocketManager:
    def __init__(self):
        self.connections: dict[int, WebSocket] = {}
        self.metadata: dict[int, dict[str, Any]] = {}
        self.disconnected_at: dict[int, datetime] = {}

    async def connect(self, id_host: int, websocket: WebSocket):
        conexao_anterior = self.connections.get(id_host)
        if conexao_anterior:
            try:
                await conexao_anterior.close()
            except Exception:
                pass
        await websocket.accept()
        agora = datetime.now(timezone.utc)
        self.disconnected_at.pop(id_host, None)
        self.connections[id_host] = websocket
        self.metadata[id_host] = {
            "connected_at": agora,
            "last_seen": agora,
            "ultimo_batch": {},
        }

    def update_batch(self, id_host: int, metricas: list[Any]):
        agora = datetime.now(timezone.utc)
        self.disconnected_at.pop(id_host, None)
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
        self.disconnected_at[id_host] = datetime.now(timezone.utc)

    def is_connected(self, id_host: int) -> bool:
        return id_host in self.connections

    def was_disconnected(self, id_host: int) -> bool:
        return id_host not in self.connections and id_host in self.disconnected_at

    def resolve_host_status(
        self,
        id_host: int,
        last_seen: datetime | None = None,
        agora_utc: datetime | None = None,
        agora_local: datetime | None = None,
    ) -> tuple[str, bool]:
        """
        Determina (status, enlace_ativo) de forma consistente entre Dashboard, Topologia e Oráculo:
        - WebSocket ativo -> ('online', True) imediatamente.
        - WebSocket encerrado (desconexão limpa ou timeout) -> ('offline', False) imediatamente,
          sem aguardar 30s/120s de expiração da última métrica gravada no banco.
        - Sem histórico de WS nesta execução (ex.: logo após restart do servidor) -> fallback
          pelo timestamp da última coleta no banco.
        """
        if self.is_connected(id_host):
            return "online", True

        if self.was_disconnected(id_host):
            return "offline", False

        agora_u = agora_utc or datetime.now(timezone.utc)
        agora_l = agora_local or datetime.now()
        diff = _segundos_desde(last_seen, agora_u, agora_l)

        if diff is None:
            return "sem_dados", False
        if diff < 15:
            return "online", True
        if diff < 60:
            return "warning", False
        return "offline", False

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
