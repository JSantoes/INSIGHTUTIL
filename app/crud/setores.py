from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from app.models.models import Setor, Host
from app.schemas import SetorCreate, SetorUpdate

async def get_setores(db: AsyncSession, ativo: bool | None = None, skip: int = 0, limit: int = 100):
    stmt = select(Setor)
    if ativo is not None:
        stmt = stmt.where(Setor.ativo == ativo)
    stmt = stmt.order_by(Setor.nome).offset(skip).limit(limit)
    result = await db.execute(stmt)
    return result.scalars().all()

async def get_setor_by_id(db: AsyncSession, id_setor: int):
    stmt = select(Setor).where(Setor.id_setor == id_setor)
    result = await db.execute(stmt)
    return result.scalars().first()

async def get_setor_by_nome(db: AsyncSession, nome: str):
    stmt = select(Setor).where(Setor.nome == nome)
    result = await db.execute(stmt)
    return result.scalars().first()

async def create_setor(db: AsyncSession, dados: SetorCreate):
    novo_setor = Setor(**dados.model_dump())
    db.add(novo_setor)
    await db.flush()
    await db.refresh(novo_setor)
    return novo_setor

async def update_setor(db: AsyncSession, setor: Setor, dados: SetorUpdate):
    for field, value in dados.model_dump(exclude_unset=True).items():
        setattr(setor, field, value)
    db.add(setor)
    await db.flush()
    await db.refresh(setor)
    return setor

async def contar_hosts_ativos(db: AsyncSession, id_setor: int) -> int:
    stmt = select(func.count(Host.id_host)).where(Host.id_setor == id_setor)
    result = await db.execute(stmt)
    return result.scalar() or 0

