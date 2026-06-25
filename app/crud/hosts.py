from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app import schemas
from app.models.models import Host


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