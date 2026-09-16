from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from pydantic import ValidationError

from app import schemas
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

            await websocket.send_json({
                "status": "sucesso",
                "id_host": host_id,
                "quantidade": quantidade,
            })
    except WebSocketDisconnect:
        manager.disconnect(host_id)
    finally:
        manager.disconnect(host_id)