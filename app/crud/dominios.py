import re

from sqlalchemy import desc, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.models import DominioBloqueado, Setor

DOMAIN_REGEX = re.compile(
    r"^(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]{2,63}$"
)


def normalizar_dominio(raw: str) -> str:
    valor = (raw or "").strip().lower()
    valor = re.sub(r"^https?://", "", valor)
    valor = valor.split("/")[0].split("?")[0].split("#")[0]
    valor = valor.split(":")[0].strip(".")
    if valor.startswith("www."):
        valor = valor[4:]
    if not valor or not DOMAIN_REGEX.match(valor):
        raise ValueError(
            f"Domínio inválido: '{raw}'. Informe um domínio válido (ex.: facebook.com, youtube.com)."
        )
    return valor


async def listar_dominios(
    db: AsyncSession,
    ativo: bool | None = None,
    id_setor: int | None = None,
    id_org: int | None = None,
) -> list[dict]:
    stmt = (
        select(DominioBloqueado, Setor.nome.label("setor_nome"))
        .outerjoin(Setor, Setor.id_setor == DominioBloqueado.id_setor)
    )
    if ativo is not None:
        stmt = stmt.where(DominioBloqueado.ativo == ativo)
    if id_setor is not None:
        stmt = stmt.where(DominioBloqueado.id_setor == id_setor)
    if id_org is not None:
        stmt = stmt.where(DominioBloqueado.id_org == id_org)
    stmt = stmt.order_by(desc(DominioBloqueado.criado_em))
    rows = (await db.execute(stmt)).all()
    return [
        {
            "id_dominio": d.id_dominio,
            "dominio": d.dominio,
            "motivo": d.motivo,
            "id_setor": d.id_setor,
            "setor_nome": setor_nome,
            "ativo": d.ativo,
            "criado_em": d.criado_em,
            "criado_por": d.criado_por,
        }
        for d, setor_nome in rows
    ]


async def get_dominio_by_id(db: AsyncSession, id_dominio: int) -> DominioBloqueado | None:
    stmt = select(DominioBloqueado).where(DominioBloqueado.id_dominio == id_dominio)
    return (await db.execute(stmt)).scalar_one_or_none()


async def get_dominio_by_nome(
    db: AsyncSession,
    dominio: str,
    id_org: int | None = None,
) -> DominioBloqueado | None:
    stmt = select(DominioBloqueado).where(func.lower(DominioBloqueado.dominio) == dominio.lower())
    if id_org is not None:
        stmt = stmt.where(DominioBloqueado.id_org == id_org)
    return (await db.execute(stmt)).scalar_one_or_none()


async def criar_dominio(
    db: AsyncSession,
    dominio: str,
    motivo: str | None,
    id_setor: int | None,
    criado_por: int | None,
    id_org: int | None = None,
) -> DominioBloqueado:
    reg = DominioBloqueado(
        dominio=dominio,
        motivo=motivo,
        id_setor=id_setor,
        id_org=id_org,
        ativo=True,
        criado_por=criado_por,
    )
    db.add(reg)
    await db.flush()
    await db.refresh(reg)
    return reg


async def atualizar_dominio(db: AsyncSession, reg: DominioBloqueado, campos: dict) -> DominioBloqueado:
    for k, v in campos.items():
        setattr(reg, k, v)
    db.add(reg)
    await db.flush()
    await db.refresh(reg)
    return reg


async def deletar_dominio(db: AsyncSession, reg: DominioBloqueado) -> None:
    await db.delete(reg)
    await db.flush()


async def listar_dominios_ativos_para_setor(
    db: AsyncSession,
    id_setor: int | None,
    id_org: int | None = None,
) -> list[str]:
    stmt = select(DominioBloqueado.dominio).where(DominioBloqueado.ativo.is_(True))
    if id_org is not None:
        stmt = stmt.where(DominioBloqueado.id_org == id_org)
    if id_setor is not None:
        stmt = stmt.where(
            or_(DominioBloqueado.id_setor.is_(None), DominioBloqueado.id_setor == id_setor)
        )
    else:
        stmt = stmt.where(DominioBloqueado.id_setor.is_(None))
    return list((await db.execute(stmt)).scalars().all())
