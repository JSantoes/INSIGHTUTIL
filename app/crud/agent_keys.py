from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.models import AgentKey


async def criar_agent_key(db: AsyncSession, id_host: int, key_hash: str) -> AgentKey:
    nova_key = AgentKey(id_host=id_host, key_hash=key_hash)
    db.add(nova_key)
    await db.commit()
    await db.refresh(nova_key)
    return nova_key


async def get_agent_key(db: AsyncSession, key_hash: str) -> AgentKey | None:
    stmt = select(AgentKey).where(
        AgentKey.key_hash == key_hash,
        AgentKey.revogada.is_(False),
    )
    result = await db.execute(stmt)
    return result.scalar_one_or_none()


async def revogar_agent_keys_host(db: AsyncSession, id_host: int) -> None:
    stmt = (
        update(AgentKey)
        .where(AgentKey.id_host == id_host, AgentKey.revogada.is_(False))
        .values(revogada=True)
    )
    await db.execute(stmt)
    await db.flush()



async def get_agent_keys_by_host(db: AsyncSession, id_host: int) -> list[AgentKey]:
    stmt = (
        select(AgentKey)
        .where(AgentKey.id_host == id_host)
        .order_by(AgentKey.id.desc())
    )
    result = await db.execute(stmt)
    return list(result.scalars().all())

