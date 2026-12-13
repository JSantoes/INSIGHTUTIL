from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.models import Host, Setor
from app.services.network_cidr import ip_pertence_ao_cidr


async def get_setores(
    db: AsyncSession,
    ativo: bool | None = None,
    id_org: int | None = None,
    skip: int = 0,
    limit: int = 100,
):
    stmt = select(Setor)
    if ativo is not None:
        stmt = stmt.where(Setor.ativo == ativo)
    if id_org is not None:
        stmt = stmt.where(Setor.id_org == id_org)
    stmt = stmt.order_by(Setor.nome).offset(skip).limit(limit)
    result = await db.execute(stmt)
    return result.scalars().all()


async def get_setor_by_id(db: AsyncSession, id_setor: int):
    stmt = select(Setor).where(Setor.id_setor == id_setor)
    result = await db.execute(stmt)
    return result.scalars().first()


async def get_setor_by_nome(db: AsyncSession, nome: str, id_org: int | None = None):
    stmt = select(Setor).where(func.lower(Setor.nome) == nome.strip().lower())
    if id_org is not None:
        stmt = stmt.where(Setor.id_org == id_org)
    result = await db.execute(stmt)
    return result.scalars().first()


async def create_setor(
    db: AsyncSession,
    nome: str,
    descricao: str | None = None,
    cidr_block: str | None = None,
    capacidade_hosts: int | None = None,
    id_org: int | None = None,
) -> Setor:
    novo_setor = Setor(
        nome=nome,
        descricao=descricao,
        cidr_block=cidr_block,
        capacidade_hosts=capacidade_hosts,
        id_org=id_org,
    )
    db.add(novo_setor)
    await db.flush()
    await db.refresh(novo_setor)
    return novo_setor


async def update_setor(db: AsyncSession, setor: Setor, campos: dict) -> Setor:
    for field, value in campos.items():
        setattr(setor, field, value)
    db.add(setor)
    await db.flush()
    await db.refresh(setor)
    return setor


async def contar_hosts_ativos(db: AsyncSession, id_setor: int) -> int:
    stmt = select(func.count(Host.id_host)).where(Host.id_setor == id_setor)
    result = await db.execute(stmt)
    return result.scalar() or 0


async def contar_hosts_por_setor_mapa(db: AsyncSession, id_org: int | None = None) -> dict[int, int]:
    stmt = (
        select(Host.id_setor, func.count(Host.id_host))
        .where(Host.id_setor.is_not(None))
        .group_by(Host.id_setor)
    )
    if id_org is not None:
        stmt = stmt.where(Host.id_org == id_org)
    result = await db.execute(stmt)
    return {row[0]: int(row[1]) for row in result.all()}


async def listar_host_ids_por_setor_mapa(db: AsyncSession, id_org: int | None = None) -> dict[int, list[int]]:
    stmt = select(Host.id_setor, Host.id_host).where(Host.id_setor.is_not(None)).order_by(Host.id_host.asc())
    if id_org is not None:
        stmt = stmt.where(Host.id_org == id_org)
    result = await db.execute(stmt)
    mapa: dict[int, list[int]] = {}
    for id_setor, id_host in result.all():
        mapa.setdefault(int(id_setor), []).append(int(id_host))
    return mapa


async def listar_host_ids_do_setor(db: AsyncSession, id_setor: int) -> list[int]:
    stmt = select(Host.id_host).where(Host.id_setor == id_setor).order_by(Host.id_host.asc())
    result = await db.execute(stmt)
    return [int(row[0]) for row in result.all()]


async def vincular_hosts_ao_setor(
    db: AsyncSession,
    setor: Setor,
    host_ids: list[int],
    org_scope: int | None = None,
    substituir: bool = False,
) -> int:
    """
    Vincula manualmente uma lista de hosts (ativos ou inativos/offline) ao setor,
    respeitando o escopo multi-tenant (`org_scope`).
    """
    alvo_ids = {int(h_id) for h_id in host_ids if h_id is not None}

    if substituir:
        atuais_stmt = select(Host).where(Host.id_setor == setor.id_setor)
        if org_scope is not None:
            atuais_stmt = atuais_stmt.where(Host.id_org == org_scope)
        for host in (await db.execute(atuais_stmt)).scalars().all():
            if host.id_host not in alvo_ids:
                host.id_setor = None
                db.add(host)

    vinculados = 0
    if alvo_ids:
        sel_stmt = select(Host).where(Host.id_host.in_(alvo_ids))
        if org_scope is not None:
            sel_stmt = sel_stmt.where(Host.id_org == org_scope)
        for host in (await db.execute(sel_stmt)).scalars().all():
            host.id_setor = setor.id_setor
            db.add(host)
            vinculados += 1

    await db.flush()
    return vinculados


async def sincronizar_hosts_por_cidr(db: AsyncSession, setor: Setor) -> int:
    """
    Associa automaticamente todos os hosts da MESMA organização cujo IP pertence ao
    cidr_block deste setor (isolamento multi-tenant garantido).
    """
    if not setor.cidr_block or not setor.ativo:
        return 0

    stmt = select(Host)
    if setor.id_org is not None:
        stmt = stmt.where(Host.id_org == setor.id_org)
    result = await db.execute(stmt)
    todos_hosts = result.scalars().all()

    enquadrados = 0
    for host in todos_hosts:
        if ip_pertence_ao_cidr(str(host.ip), setor.cidr_block):
            if host.id_setor != setor.id_setor:
                host.id_setor = setor.id_setor
                db.add(host)
            enquadrados += 1

    await db.flush()
    return enquadrados
