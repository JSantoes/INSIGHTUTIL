from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app import schemas, tasks
from app.core.dependencies import get_current_user, require_agent_key
from app.crud import metricas as crud_metricas
from app.models.models import AgentKey, Usuario
from app.services.database import get_db

router = APIRouter(prefix="/api/v1/metricas", tags=["Métricas"])


from datetime import datetime
from typing import Literal

@router.post("/")
async def registrar_metrica(
    metrica: schemas.MetricaCreate,
    background_tasks: BackgroundTasks,
    agent_key: AgentKey = Depends(require_agent_key),
):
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
    from app.crud.setores import get_setor_by_id
    setor = await get_setor_by_id(db, id_setor)
    if not setor:
        raise HTTPException(status_code=404, detail="Setor não encontrado")
    
    return await crud_metricas.get_metricas_por_setor(db, id_setor, desde, bucket)


@router.get("/", response_model=list[schemas.MetricaResponse])
async def listar_metricas(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    db: AsyncSession = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    return await crud_metricas.get_metricas(db, skip, limit)


@router.get("/host/{id_host}", response_model=list[schemas.MetricaResponse])
async def listar_metricas_por_host(
    id_host: int,
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    db: AsyncSession = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    return await crud_metricas.get_metricas_by_host(db, id_host, skip, limit)

@router.get("/ultimas/{id_host}")
async def ultimas_metricas_por_host(
    id_host: int,
    db: AsyncSession = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    metricas = await crud_metricas.get_ultimas_por_host(db, id_host)

    if not metricas:
        raise HTTPException(status_code=404, detail=f"Sem métricas para o host {id_host}")

    ultimas: dict = {}
    for m in metricas:
        chave = m.tipo_metrica.value if hasattr(m.tipo_metrica, "value") else str(m.tipo_metrica)
        if chave not in ultimas:
            ultimas[chave] = {
                "tipo_metrica": chave,
                "valor": m.valor,
                "unidade": m.unidade.value if hasattr(m.unidade, "value") else str(m.unidade),
                "data_coleta": m.data_coleta.isoformat(),
            }

    return {"id_host": id_host, "metricas": ultimas}