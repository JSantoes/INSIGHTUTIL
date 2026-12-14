import os
import secrets
from dataclasses import dataclass

from dotenv import load_dotenv
from fastapi import Depends, HTTPException, Request, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import hash_agent_key, verify_access_token
from app.core.tenant import is_oracle, is_oracle_mode_enabled
from app.crud import organizacoes as crud_orgs
from app.crud.agent_keys import get_agent_key
from app.crud.usuarios import get_usuario_by_id
from app.models.models import AgentKey, Usuario
from app.services.database import get_db

load_dotenv()


@dataclass
class BootstrapContext:
    raw_key: str
    id_org: int | None
    org_nome: str | None = None
    is_global: bool = False


async def get_current_user(
    request: Request,
    db: AsyncSession = Depends(get_db),
) -> Usuario:
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Token inválido ou expirado",
        headers={"WWW-Authenticate": "Bearer"},
    )

    auth_header = request.headers.get("Authorization")
    if not auth_header or not auth_header.startswith("Bearer "):
        raise credentials_exception

    token = auth_header.split(" ", 1)[1].strip()
    if not token:
        raise credentials_exception

    payload = verify_access_token(token)
    if not payload:
        raise credentials_exception

    sub = payload.get("sub")
    if not sub:
        raise credentials_exception

    try:
        id_user = int(sub)
    except (TypeError, ValueError):
        raise credentials_exception

    usuario = await get_usuario_by_id(db, id_user)
    if not usuario:
        raise credentials_exception

    if usuario.ativo is False:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Usuário inativo",
        )

    return usuario


def require_papel(*papeis: str):
    async def dependency(current_user: Usuario = Depends(get_current_user)) -> Usuario:
        if current_user.papel in papeis:
            return current_user
        # Perfil oraculo (quando habilitado) herda permissões administrativas
        if "admin" in papeis and is_oracle(current_user):
            return current_user
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"Acesso restrito. Requer papel: {', '.join(papeis)}",
        )

    return dependency


async def require_agent_key(
    request: Request,
    db: AsyncSession = Depends(get_db),
) -> AgentKey:
    raw_key = request.headers.get("X-Agent-Key")
    if not raw_key:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="X-Agent-Key ausente ou inválida",
        )

    key_hash = hash_agent_key(raw_key)
    agent_key = await get_agent_key(db, key_hash)
    if not agent_key:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="X-Agent-Key inválida ou revogada",
        )

    return agent_key


async def require_bootstrap_key(
    request: Request,
    db: AsyncSession = Depends(get_db),
) -> BootstrapContext:
    """
    Aceita:
    1) Chave de vínculo exclusiva da Organização (`enrollment_key`, ex.: iu_...) — vincula host à tutela da org;
    2) Chave global `AGENT_BOOTSTRAP_KEY` da instância — vincula host à organização padrão.
    """
    received_key = (request.headers.get("X-Admin-Bootstrap-Key") or "").strip()
    if not received_key:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="X-Admin-Bootstrap-Key ausente ou inválida",
        )

    # 1. Tenta resolver organização pela enrollment_key (SHA-256)
    org = await crud_orgs.get_organizacao_by_enrollment_key(db, received_key)
    if org is not None:
        return BootstrapContext(
            raw_key=received_key,
            id_org=org.id_org,
            org_nome=org.nome,
            is_global=False,
        )

    # 2. Fallback: chave global da instância -> prioriza a organização do perfil Oráculo
    expected_key = os.getenv("AGENT_BOOTSTRAP_KEY", "").strip().strip('"').strip("'")
    if expected_key and secrets.compare_digest(received_key, expected_key):
        org_alvo = None
        if is_oracle_mode_enabled():
            oracle_user = (
                await db.execute(
                    select(Usuario)
                    .where(Usuario.papel == "oraculo", Usuario.ativo.is_(True))
                    .order_by(Usuario.id_user.asc())
                    .limit(1)
                )
            ).scalar_one_or_none()
            if oracle_user and oracle_user.id_org is not None:
                org_alvo = await crud_orgs.get_organizacao_by_id(db, oracle_user.id_org)
        if org_alvo is None:
            org_alvo = await crud_orgs.get_organizacao_padrao(db)
        return BootstrapContext(
            raw_key=received_key,
            id_org=org_alvo.id_org if org_alvo else None,
            org_nome=org_alvo.nome if org_alvo else None,
            is_global=True,
        )

    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="X-Admin-Bootstrap-Key ausente ou inválida",
    )


async def require_bootstrap_or_admin(
    request: Request,
    db: AsyncSession = Depends(get_db),
) -> Usuario | BootstrapContext:
    if request.headers.get("X-Admin-Bootstrap-Key"):
        return await require_bootstrap_key(request, db)

    current_user = await get_current_user(request, db)
    if current_user.papel != "admin" and not is_oracle(current_user):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Acesso restrito. Requer papel: admin",
        )
    return current_user


async def require_bootstrap_or_agent_key(
    request: Request,
    db: AsyncSession = Depends(get_db),
) -> AgentKey | BootstrapContext:
    if request.headers.get("X-Agent-Key"):
        return await require_agent_key(request, db)

    if request.headers.get("X-Admin-Bootstrap-Key"):
        return await require_bootstrap_key(request, db)

    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Credencial de agente ou bootstrap ausente",
    )
