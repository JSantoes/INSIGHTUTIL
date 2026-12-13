from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app import schemas
from app.models.models import Host


async def get_hosts(
    db: AsyncSession,
    ativo: bool | None = None,
    id_setor: int | None = None,
    id_org: int | None = None,
    skip: int = 0,
    limit: int = 100,
):
    query = select(Host)
    if ativo is not None:
        query = query.where(Host.ativo == ativo)
    if id_setor is not None:
        query = query.where(Host.id_setor == id_setor)
    if id_org is not None:
        query = query.where(Host.id_org == id_org)
    query = query.order_by(Host.id_host.asc()).offset(skip).limit(limit)
    resultado = await db.execute(query)
    return resultado.scalars().all()


async def get_host_by_id(db: AsyncSession, id_host: int) -> Host | None:
    query = select(Host).where(Host.id_host == id_host)
    resultado = await db.execute(query)
    return resultado.scalar_one_or_none()


async def get_host_by_mac(db: AsyncSession, mac_address: str) -> Host | None:
    query = select(Host).where(Host.mac_address == mac_address)
    resultado = await db.execute(query)
    return resultado.scalar_one_or_none()


async def create_host(
    db: AsyncSession,
    host_data: schemas.HostCreate,
    id_setor: int | None = None,
    id_org: int | None = None,
    owner_user_id: int | None = None,
) -> Host:
    dados = host_data.model_dump()
    if id_setor is not None:
        dados["id_setor"] = id_setor
    if id_org is not None:
        dados["id_org"] = id_org
    if owner_user_id is not None:
        dados["owner_user_id"] = owner_user_id
    novo_host = Host(**dados)
    db.add(novo_host)
    await db.flush()
    await db.refresh(novo_host)
    return novo_host


async def atribuir_setor(db: AsyncSession, host: Host, id_setor: int | None):
    host.id_setor = id_setor
    db.add(host)
    await db.flush()
    await db.refresh(host)
    return host
