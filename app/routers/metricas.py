from datetime import datetime, timezone
from typing import Literal

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app import schemas, tasks
from app.core.dependencies import get_current_user, require_agent_key
from app.core.tenant import assert_same_org, is_oracle
from app.crud import hosts as crud_hosts
from app.crud import metricas as crud_metricas
from app.crud import setores as crud_setores
from app.models.models import AgentKey, Usuario
from app.services.database import get_db
from app.services.websocket_manager import manager

router = APIRouter(prefix="/api/v1/metricas", tags=["Métricas"])


@router.post("/")
async def registrar_metrica(
    metrica: schemas.MetricaCreate,
    background_tasks: BackgroundTasks,
    agent_key: AgentKey = Depends(require_agent_key),
):
    # OWASP A01: impede que um agente envie métricas em nome de outro host
    if agent_key.id_host != metrica.id_host:
        raise HTTPException(status_code=403, detail="X-Agent-Key não autorizada para este host")
    background_tasks.add_task(tasks.salvar_metrica_db, metrica)
    return {"status": "sucesso", "mensagem": "Métrica enfileirada para gravação segura."}


@router.get("/setor/{id_setor}", response_model=list[schemas.MetricaSetorBucket])
async def listar_metricas_por_setor(
    id_setor: int,
    desde: datetime,
    bucket: Literal["1 minute", "5 minutes", "15 minutes", "1 hour"] = "5 minutes",
    db: AsyncSession = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    setor = await crud_setores.get_setor_by_id(db, id_setor)
    if not setor:
        raise HTTPException(status_code=404, detail="Setor não encontrado")
    assert_same_org(current_user, setor.id_org, "Setor")
    return await crud_metricas.get_metricas_por_setor(db, id_setor, desde, bucket)


@router.get("/", response_model=list[schemas.MetricaResponse])
async def listar_metricas(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    db: AsyncSession = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    if not is_oracle(current_user):
        raise HTTPException(
            status_code=403,
            detail="Consulte métricas filtradas por host (/host/{id}) ou setor (/setor/{id}).",
        )
    return await crud_metricas.get_metricas(db, skip, limit)


@router.get("/host/{id_host}", response_model=list[schemas.MetricaResponse])
async def listar_metricas_por_host(
    id_host: int,
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    db: AsyncSession = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    host = await crud_hosts.get_host_by_id(db, id_host)
    if not host:
        raise HTTPException(status_code=404, detail="Host não encontrado")
    assert_same_org(current_user, host.id_org, "Host")
    return await crud_metricas.get_metricas_by_host(db, id_host, skip, limit)


@router.get("/ultimas/{id_host}")
async def ultimas_metricas_por_host(
    id_host: int,
    db: AsyncSession = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    host = await crud_hosts.get_host_by_id(db, id_host)
    if not host:
        raise HTTPException(status_code=404, detail="Host não encontrado")
    assert_same_org(current_user, host.id_org, "Host")

    metricas = await crud_metricas.get_ultimas_por_host(db, id_host)

    ultimas: dict = {}
    last_db_ts: datetime | None = None
    for m in metricas:
        chave = m.tipo_metrica.value if hasattr(m.tipo_metrica, "value") else str(m.tipo_metrica)
        if chave not in ultimas:
            ultimas[chave] = {
                "tipo_metrica": chave,
                "valor": m.valor,
                "unidade": m.unidade.value if hasattr(m.unidade, "value") else str(m.unidade),
                "data_coleta": m.data_coleta.isoformat(),
            }
            if m.data_coleta and (last_db_ts is None or m.data_coleta > last_db_ts):
                last_db_ts = m.data_coleta

    ws_meta = manager.get_host_metadata(id_host)
    last_seen = ws_meta["last_seen"] if ws_meta and ws_meta.get("last_seen") else last_db_ts
    status_host, _ = manager.resolve_host_status(
        id_host,
        last_seen=last_seen,
        agora_utc=datetime.now(timezone.utc),
        agora_local=datetime.now(),
    )

    return {
        "id_host": id_host,
        "ws_conectado": manager.is_connected(id_host),
        "status": status_host,
        "metricas": ultimas,
    }
