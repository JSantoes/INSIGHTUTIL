from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from pydantic import ValidationError
from starlette.websockets import WebSocketState

from app import schemas
from app.core.security import hash_agent_key
from app.crud import agent_keys as crud_agent_keys
from app.crud import metricas as crud_metricas
from app.services.alert_engine import avaliar_metricas_e_gerar_alertas
from app.services.database import AsyncSessionLocal
from app.services.websocket_manager import manager

router = APIRouter(tags=["WebSocket"])


async def _send_json_safe(websocket: WebSocket, payload: dict) -> bool:
    """Envia JSON somente se a conexão ainda estiver aberta, evitando RuntimeError."""
    if websocket.application_state != WebSocketState.CONNECTED:
        return False
    try:
        await websocket.send_json(payload)
        return True
    except (WebSocketDisconnect, RuntimeError):
        return False


async def _close_safe(websocket: WebSocket, code: int = 1000, reason: str = "") -> None:
    if websocket.application_state != WebSocketState.CONNECTED:
        return
    try:
        await websocket.close(code=code, reason=reason)
    except (WebSocketDisconnect, RuntimeError):
        pass


@router.websocket("/ws/agente")
async def receber_metricas(websocket: WebSocket):
    id_host = websocket.query_params.get("id_host")
    if id_host is None or not id_host.isdigit() or int(id_host) <= 0:
        await _close_safe(websocket, code=1008, reason="id_host inválido")
        return

    host_id = int(id_host)
    await manager.connect(host_id, websocket)
    try:
        try:
            primeiro_frame = await websocket.receive_json()
        except ValueError:
            await _send_json_safe(websocket, {"status": "erro", "mensagem": "Frame de autenticação inválido"})
            await _close_safe(websocket, code=1008, reason="Frame de autenticação inválido")
            return

        raw_key = None
        if isinstance(primeiro_frame, dict) and isinstance(primeiro_frame.get("auth"), dict):
            raw_key = primeiro_frame["auth"].get("x_agent_key")

        if not raw_key or not isinstance(raw_key, str):
            await _send_json_safe(websocket, {"status": "erro", "mensagem": "x_agent_key ausente"})
            await _close_safe(websocket, code=1008, reason="x_agent_key ausente")
            return

        key_hash = hash_agent_key(raw_key)
        async with AsyncSessionLocal() as db:
            agent_key = await crud_agent_keys.get_agent_key(db, key_hash)

        if not agent_key or agent_key.id_host != host_id:
            await _send_json_safe(websocket, {"status": "erro", "mensagem": "x_agent_key inválida"})
            await _close_safe(websocket, code=1008, reason="x_agent_key inválida")
            return

        if not await _send_json_safe(websocket, {"status": "autenticado"}):
            return

        while True:
            try:
                batch = schemas.MetricaBatch.model_validate(await websocket.receive_json())
            except (ValidationError, ValueError):
                if not await _send_json_safe(websocket, {"status": "erro", "mensagem": "Batch inválido"}):
                    break
                continue

            if batch.id_host != host_id:
                if not await _send_json_safe(websocket, {"status": "erro", "mensagem": "id_host divergente"}):
                    break
                continue

            try:
                async with AsyncSessionLocal() as db:
                    quantidade = await crud_metricas.create_metricas_batch(db, batch)
                    try:
                        await avaliar_metricas_e_gerar_alertas(db, host_id, batch.metricas)
                    except Exception:
                        await db.rollback()
            except Exception:
                if not await _send_json_safe(websocket, {"status": "erro", "mensagem": "Falha ao persistir batch"}):
                    break
                continue

            manager.update_batch(host_id, batch.metricas)

            if not await _send_json_safe(
                websocket,
                {
                    "status": "sucesso",
                    "id_host": host_id,
                    "quantidade": quantidade,
                },
            ):
                break
    except (WebSocketDisconnect, RuntimeError):
        pass
    finally:
        manager.disconnect(host_id, websocket)
