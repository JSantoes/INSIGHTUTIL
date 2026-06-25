from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from sqlalchemy import desc

from app import schemas, tasks
from app.models.models import Metrica
from app.services.database import engine, get_db, check_db_connection, AsyncSessionLocal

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


@router.get("/ultimas/{id_host}")
async def ultimas_metricas_por_host(
    id_host: int,
    db: AsyncSession = Depends(get_db)
):
    """
    Retorna o valor mais recente de cada tipo de métrica para um host.

    Útil para dashboards que mostram o "estado atual" de cada agente.
    Resposta no formato: { "cpu_uso": {...}, "ram_uso": {...}, ... }
    """
    # Subquery: a métrica mais recente por tipo_metrica para este host
    sub = (
        select(
            Metrica.tipo_metrica,
            Metrica.id_metrica,
            Metrica.valor,
            Metrica.unidade,
            Metrica.data_coleta,
        )
        .where(Metrica.id_host == id_host)
        .order_by(Metrica.tipo_metrica, Metrica.data_coleta.desc())
    ).subquery()

    # DISTINCT ON não é trivial no SQLAlchemy core; usamos uma abordagem simples:
    # pegamos as últimas N métricas e deduplicamos em Python.
    limite_amostra = 200  # suficiente para cobrir todos os tipos de métrica
    resultado = await db.execute(
        select(Metrica)
        .where(Metrica.id_host == id_host)
        .order_by(Metrica.data_coleta.desc())
        .limit(limite_amostra)
    )
    metricas = resultado.scalars().all()

    if not metricas:
        raise HTTPException(status_code=404, detail=f"Sem métricas para o host {id_host}")

    # Mantém apenas a primeira ocorrência (mais recente) de cada tipo_metrica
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
