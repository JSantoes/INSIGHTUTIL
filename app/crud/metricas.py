from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from app import schemas
from app.models.models import Metrica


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