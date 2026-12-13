import re
import secrets
from datetime import datetime

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import hash_agent_key
from app.models.models import Organizacao


def _slugify(nome: str) -> str:
    base = re.sub(r"[^a-z0-9]+", "-", (nome or "instancia").strip().lower()).strip("-")
    base = (base or "instancia")[:80]
    sufixo = secrets.token_hex(3)
    return f"{base}-{sufixo}"


def gerar_enrollment_key() -> tuple[str, str, str]:
    """Retorna (raw_key, sha256_hash, prefix_visivel)."""
    raw = f"iu_{secrets.token_hex(24)}"
    return raw, hash_agent_key(raw), f"{raw[:10]}..."


async def get_organizacao_by_id(db: AsyncSession, id_org: int) -> Organizacao | None:
    stmt = select(Organizacao).where(Organizacao.id_org == id_org)
    return (await db.execute(stmt)).scalar_one_or_none()


async def get_organizacao_padrao(db: AsyncSession) -> Organizacao | None:
    stmt = select(Organizacao).order_by(Organizacao.id_org.asc()).limit(1)
    return (await db.execute(stmt)).scalar_one_or_none()


async def get_organizacao_by_enrollment_key(db: AsyncSession, raw_key: str) -> Organizacao | None:
    if not raw_key:
        return None
    key_hash = hash_agent_key(raw_key.strip())
    stmt = select(Organizacao).where(
        Organizacao.enrollment_key_hash == key_hash,
        Organizacao.ativo.is_(True),
    )
    return (await db.execute(stmt)).scalar_one_or_none()


async def criar_organizacao(
    db: AsyncSession,
    nome: str,
    origem_instalacao: str = "web",
    versao_app: str = "1.0.0",
) -> tuple[Organizacao, str]:
    raw_key, key_hash, prefix = gerar_enrollment_key()
    org = Organizacao(
        nome=nome.strip()[:120],
        slug=_slugify(nome),
        enrollment_key_hash=key_hash,
        enrollment_key_prefix=prefix,
        origem_instalacao=origem_instalacao[:60],
        versao_app=versao_app[:30],
        ativo=True,
        ultima_atividade=datetime.now(),
    )
    db.add(org)
    await db.flush()
    await db.refresh(org)
    return org, raw_key


async def rotacionar_enrollment_key(db: AsyncSession, org: Organizacao) -> str:
    raw_key, key_hash, prefix = gerar_enrollment_key()
    org.enrollment_key_hash = key_hash
    org.enrollment_key_prefix = prefix
    org.ultima_atividade = datetime.now()
    db.add(org)
    await db.flush()
    await db.refresh(org)
    return raw_key


async def listar_organizacoes(db: AsyncSession) -> list[Organizacao]:
    stmt = select(Organizacao).order_by(Organizacao.id_org.asc())
    return list((await db.execute(stmt)).scalars().all())
