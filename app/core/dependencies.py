import os
import secrets

from dotenv import load_dotenv
from fastapi import Depends, HTTPException, Request, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import hash_agent_key, verify_access_token
from app.crud.agent_keys import get_agent_key
from app.crud.usuarios import get_usuario_by_id
from app.models.models import AgentKey, Usuario
from app.services.database import get_db

load_dotenv()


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
        if current_user.papel not in papeis:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Acesso restrito. Requer papel: {', '.join(papeis)}",
            )
        return current_user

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


async def require_bootstrap_key(request: Request) -> str:
    expected_key = os.getenv("AGENT_BOOTSTRAP_KEY", "")
    received_key = request.headers.get("X-Admin-Bootstrap-Key", "")

    if not expected_key or not received_key or not secrets.compare_digest(received_key, expected_key):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="X-Admin-Bootstrap-Key ausente ou inválida",
        )

    return received_key


async def require_bootstrap_or_admin(
    request: Request,
    db: AsyncSession = Depends(get_db),
) -> Usuario | str:
    if request.headers.get("X-Admin-Bootstrap-Key"):
        return await require_bootstrap_key(request)

    current_user = await get_current_user(request, db)
    if current_user.papel != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Acesso restrito. Requer papel: admin",
        )
    return current_user


async def require_bootstrap_or_agent_key(
    request: Request,
    db: AsyncSession = Depends(get_db),
) -> AgentKey | str:
    if request.headers.get("X-Agent-Key"):
        return await require_agent_key(request, db)

    if request.headers.get("X-Admin-Bootstrap-Key"):
        return await require_bootstrap_key(request)

    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Credencial de agente ou bootstrap ausente",
    )
