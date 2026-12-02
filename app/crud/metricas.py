from datetime import datetime
from sqlalchemy import desc, select, func, cast, literal, text
from sqlalchemy.types import Interval
from sqlalchemy.ext.asyncio import AsyncSession

from app import schemas
from app.models.models import Metrica, Host


async def create_metricas_batch(db: AsyncSession, batch: schemas.MetricaBatch) -> int:
    metricas = [
        Metrica(
            id_host=batch.id_host,
            tipo_metrica=metrica.tipo_metrica,
            valor=metrica.valor,
            unidade=metrica.unidade,
        )
        for metrica in batch.metricas
    ]
    db.add_all(metricas)
    await db.commit()
    return len(metricas)


async def get_metricas(db: AsyncSession, skip: int = 0, limit: int = 100):
    query = select(Metrica).order_by(desc(Metrica.data_coleta)).offset(skip).limit(limit)
    resultado = await db.execute(query)
    return resultado.scalars().all()


async def get_metricas_by_host(db: AsyncSession, id_host: int, skip: int = 0, limit: int = 100):
    query = (
        select(Metrica)
        .where(Metrica.id_host == id_host)
        .order_by(desc(Metrica.data_coleta))
        .offset(skip)
        .limit(limit)
    )
    resultado = await db.execute(query)
    return resultado.scalars().all()

async def get_ultimas_por_host(db: AsyncSession, id_host: int, amostra: int = 200):
    query = (
        select(Metrica)
        .where(Metrica.id_host == id_host)
        .order_by(desc(Metrica.data_coleta))
        .limit(amostra)
    )
    resultado = await db.execute(query)
    return resultado.scalars().all()

async def get_ultimas_metricas_todos_hosts(db: AsyncSession):
    """
    Retorna a métrica mais recente de cada tipo para cada host em uma única
    consulta utilizando DISTINCT ON nativo do PostgreSQL.
    """
    query = (
        select(Metrica)
        .distinct(Metrica.id_host, Metrica.tipo_metrica)
        .order_by(Metrica.id_host, Metrica.tipo_metrica, desc(Metrica.data_coleta))
    )
    resultado = await db.execute(query)
    return resultado.scalars().all()


async def get_metricas_por_setor(db: AsyncSession, id_setor: int, desde: datetime, bucket: str = "5 minutes"):
    # Usa date_bin nativo do PostgreSQL 14+ (compativel tanto com PostgreSQL padrao
    # do Render quanto com TimescaleDB, sem depender da extensao time_bucket).
    bucket_expr = func.date_bin(
        cast(literal(bucket), Interval),
        Metrica.data_coleta,
        text("TIMESTAMP '2000-01-01 00:00:00'"),
    ).label("bucket")
    query = (
        select(
            bucket_expr,
            Metrica.tipo_metrica,
            func.avg(Metrica.valor).label("media"),
            func.max(Metrica.valor).label("maximo")
        )
        .join(Host, Host.id_host == Metrica.id_host)
        .where(Host.id_setor == id_setor, Metrica.data_coleta >= desde)
        .group_by(bucket_expr, Metrica.tipo_metrica)
        .order_by(bucket_expr)
    )
    resultado = await db.execute(query)
    return resultado.all()