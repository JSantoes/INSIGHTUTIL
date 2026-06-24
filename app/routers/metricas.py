from fastapi import APIRouter, BackgroundTasks, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app import schemas, tasks
from app.crud import metricas as crud_metricas
from app.services.database import get_db

router = APIRouter(prefix="/api/v1/metricas", tags=["Métricas"])


@router.post("/")
async def registrar_metrica(metrica: schemas.MetricaCreate, background_tasks: BackgroundTasks):
    background_tasks.add_task(tasks.salvar_metrica_db, metrica)
    return {"status": "sucesso", "mensagem": "Métrica enfileirada para gravação segura."}


@router.get("/", response_model=list[schemas.MetricaResponse])
async def listar_metricas(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    db: AsyncSession = Depends(get_db),
):
    return await crud_metricas.get_metricas(db, skip, limit)


@router.get("/host/{id_host}", response_model=list[schemas.MetricaResponse])
async def listar_metricas_por_host(
    id_host: int,
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    db: AsyncSession = Depends(get_db),
):
    return await crud_metricas.get_metricas_by_host(db, id_host, skip, limit)