from fastapi import APIRouter, BackgroundTasks, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from sqlalchemy import desc

from app import schemas, tasks
from app.models.models import Metrica
from app.database import get_db

# Criamos o router com um prefixo. 
# Assim, todas as rotas aqui dentro já começam com /api/v1/metricas automaticamente.
router = APIRouter(
    prefix="/api/v1/metricas",
    tags=["Métricas"]
)

@router.post("/")
async def registrar_metrica(
    metrica: schemas.MetricaCreate, 
    background_tasks: BackgroundTasks
):
    # 1. Enfileira a métrica para processamento em background
    # A validação do host acontece automaticamente no banco (FK constraint)
    # Erros são capturados e logados na função assíncrona
    background_tasks.add_task(tasks.salvar_metrica_db, metrica)

    # 2. Responde imediatamente ao cliente
    return {"status": "sucesso", "mensagem": "Métrica enfileirada para gravação segura."}


@router.get("/", response_model=list[schemas.MetricaResponse])
async def listar_metricas(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    db: AsyncSession = Depends(get_db)
):
    """
    Lista todas as métricas com paginação.
    
    - **skip**: número de registros a pular (padrão: 0)
    - **limit**: número máximo de registros a retornar (padrão: 100, máx: 1000)
    """
    query = select(Metrica).order_by(desc(Metrica.data_coleta)).offset(skip).limit(limit)
    resultado = await db.execute(query)
    metricas = resultado.scalars().all()
    return metricas


@router.get("/host/{id_host}", response_model=list[schemas.MetricaResponse])
async def listar_metricas_por_host(
    id_host: int,
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    db: AsyncSession = Depends(get_db)
):
    """
    Lista todas as métricas de um host específico.
    
    - **id_host**: ID do host
    - **skip**: número de registros a pular (padrão: 0)
    - **limit**: número máximo de registros a retornar (padrão: 100, máx: 1000)
    """
    query = (
        select(Metrica)
        .where(Metrica.id_host == id_host)
        .order_by(desc(Metrica.data_coleta))
        .offset(skip)
        .limit(limit)
    )
    resultado = await db.execute(query)
    metricas = resultado.scalars().all()
    return metricas


@router.get("/", response_model=list[schemas.MetricaResponse])
async def listar_metricas(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    db: AsyncSession = Depends(get_db)
):
    """
    Lista todas as métricas com paginação.
    
    - **skip**: número de registros a pular (padrão: 0)
    - **limit**: número máximo de registros a retornar (padrão: 100, máx: 1000)
    """
    query = select(Metrica).order_by(desc(Metrica.data_coleta)).offset(skip).limit(limit)
    resultado = await db.execute(query)
    metricas = resultado.scalars().all()
    return metricas


@router.get("/host/{id_host}", response_model=list[schemas.MetricaResponse])
async def listar_metricas_por_host(
    id_host: int,
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    db: AsyncSession = Depends(get_db)
):
    """
    Lista todas as métricas de um host específico.
    
    - **id_host**: ID do host
    - **skip**: número de registros a pular (padrão: 0)
    - **limit**: número máximo de registros a retornar (padrão: 100, máx: 1000)
    """
    query = (
        select(Metrica)
        .where(Metrica.id_host == id_host)
        .order_by(desc(Metrica.data_coleta))
        .offset(skip)
        .limit(limit)
    )
    resultado = await db.execute(query)
    metricas = resultado.scalars().all()
    return metricas