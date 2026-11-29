from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from pydantic import ValidationError

from app import schemas
from app.core.security import hash_agent_key
from app.crud import agent_keys as crud_agent_keys
from app.crud import metricas as crud_metricas
from app.services.database import AsyncSessionLocal
from app.services.websocket_manager import manager

router = APIRouter(tags=["WebSocket"])


@router.websocket("/ws/agente")
async def receber_metricas(websocket: WebSocket):
    id_host = websocket.query_params.get("id_host")
    if id_host is None or not id_host.isdigit() or int(id_host) <= 0:
        await websocket.close(code=1008, reason="id_host inválido")
        return

    host_id = int(id_host)
    await manager.connect(host_id, websocket)
    try:
        try:
            primeiro_frame = await websocket.receive_json()
        except ValueError:
            await websocket.send_json({"status": "erro", "mensagem": "Frame de autenticação inválido"})
            await websocket.close(code=1008, reason="Frame de autenticação inválido")
            return

        raw_key = None
        if isinstance(primeiro_frame, dict) and isinstance(primeiro_frame.get("auth"), dict):
            raw_key = primeiro_frame["auth"].get("x_agent_key")

        if not raw_key or not isinstance(raw_key, str):
            await websocket.send_json({"status": "erro", "mensagem": "x_agent_key ausente"})
            await websocket.close(code=1008, reason="x_agent_key ausente")
            return

        key_hash = hash_agent_key(raw_key)
        async with AsyncSessionLocal() as db:
            agent_key = await crud_agent_keys.get_agent_key(db, key_hash)

        if not agent_key or agent_key.id_host != host_id:
            await websocket.send_json({"status": "erro", "mensagem": "x_agent_key inválida"})
            await websocket.close(code=1008, reason="x_agent_key inválida")
            return

        await websocket.send_json({"status": "autenticado"})

        while True:
            try:
                batch = schemas.MetricaBatch.model_validate(await websocket.receive_json())
            except (ValidationError, ValueError):
                await websocket.send_json({"status": "erro", "mensagem": "Batch inválido"})
                continue

            if batch.id_host != host_id:
                await websocket.send_json({"status": "erro", "mensagem": "id_host divergente"})
                continue

            try:
                async with AsyncSessionLocal() as db:
                    quantidade = await crud_metricas.create_metricas_batch(db, batch)
            except Exception:
                await websocket.send_json({"status": "erro", "mensagem": "Falha ao persistir batch"})
                continue

            manager.update_batch(host_id, batch.metricas)

            await websocket.send_json({
                "status": "sucesso",
                "id_host": host_id,
                "quantidade": quantidade,
            })
    except WebSocketDisconnect:
        pass
    finally:
        manager.disconnect(host_id, websocket)