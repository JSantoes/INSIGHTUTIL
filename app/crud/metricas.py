from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.models import Metrica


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