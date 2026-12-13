from datetime import datetime, timezone

from sqlalchemy import delete, or_, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import hash_password
from app.models.models import RefreshToken, Usuario
from app.schemas import UsuarioCreate


async def get_usuario_by_email(db: AsyncSession, email: str) -> Usuario | None:
    stmt = select(Usuario).where(Usuario.email == email)
    result = await db.execute(stmt)
    return result.scalar_one_or_none()


async def get_usuario_by_id(db: AsyncSession, id_user: int) -> Usuario | None:
    stmt = select(Usuario).where(Usuario.id_user == id_user)
    result = await db.execute(stmt)
    return result.scalar_one_or_none()


async def criar_usuario(db: AsyncSession, dados: UsuarioCreate) -> Usuario:
    usuario = Usuario(
        nome=dados.nome,
        email=dados.email,
        senha_hash=hash_password(dados.senha),
        papel=dados.papel,
        ativo=True,
    )
    db.add(usuario)
    await db.flush()
    await db.refresh(usuario)
    return usuario


async def criar_refresh_token(
    db: AsyncSession,
    id_user: int,
    token_hash: str,
    expira_em: datetime,
) -> RefreshToken:
    if expira_em.tzinfo is not None:
        expira_em = expira_em.astimezone(timezone.utc).replace(tzinfo=None)
    registro = RefreshToken(
        id_user=id_user,
        token=token_hash,
        expira_em=expira_em,
    )
    db.add(registro)
    await db.flush()
    await db.refresh(registro)
    return registro


async def get_refresh_token(db: AsyncSession, token_hash: str) -> RefreshToken | None:
    stmt = select(RefreshToken).where(RefreshToken.token == token_hash)
    result = await db.execute(stmt)
    return result.scalar_one_or_none()


async def revogar_refresh_token(db: AsyncSession, token_hash: str) -> None:
    stmt = (
        update(RefreshToken)
        .where(RefreshToken.token == token_hash)
        .values(revogado=True)
    )
    await db.execute(stmt)
    await db.flush()


async def limpar_tokens_expirados(db: AsyncSession) -> int:
    agora = datetime.now(timezone.utc).replace(tzinfo=None)
    stmt = delete(RefreshToken).where(
        or_(
            RefreshToken.revogado.is_(True),
            RefreshToken.expira_em <= agora,
        )
    )
    result = await db.execute(stmt)
    await db.flush()
    return result.rowcount or 0

