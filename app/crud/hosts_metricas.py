from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from app import schemas
from app.models.models import Host, Metrica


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


async def get_host_by_mac(db: AsyncSession, mac_address: str) -> Host | None:
    query = select(Host).where(Host.mac_address == mac_address)
    resultado = await db.execute(query)
    return resultado.scalar_one_or_none()


async def create_host(db: AsyncSession, host_data: schemas.HostCreate) -> Host:
    novo_host = Host(**host_data.model_dump())
    db.add(novo_host)
    await db.commit()
    await db.refresh(novo_host)
    return novo_host