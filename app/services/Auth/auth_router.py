import os
import secrets
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import (
    get_current_user,
    require_bootstrap_or_admin,
    require_papel,
)
from app.core.security import (
    create_access_token,
    hash_agent_key,
    verify_password,
)
from app.crud.agent_keys import (
    criar_agent_key,
    get_agent_keys_by_host,
    revogar_agent_keys_host,
)
from app.crud.hosts import get_host_by_id
from app.crud.usuarios import (
    criar_refresh_token,
    criar_usuario,
    get_refresh_token,
    get_usuario_by_email,
    get_usuario_by_id,
    revogar_refresh_token,
)
from app.models.models import Usuario
from app.schemas import (
    AgentKeyCreate,
    AgentKeyCreated,
    AgentKeyOut,
    UsuarioCreate,
    UsuarioLogin,
    UsuarioOut,
)
from app.services.database import get_db

router = APIRouter(prefix="/auth", tags=["Autenticação"])

ENV = os.getenv("ENV", "development")
COOKIE_SECURE_ENV = os.getenv("COOKIE_SECURE", "").strip().lower()
REFRESH_TOKEN_EXPIRE_HOURS = int(os.getenv("REFRESH_TOKEN_EXPIRE_HOURS", 8))


def _is_cookie_secure(request: Request | None = None) -> bool:
    if COOKIE_SECURE_ENV in ("true", "1", "yes"):
        return True
    if COOKIE_SECURE_ENV in ("false", "0", "no"):
        return False
    if request is not None:
        return request.url.scheme == "https"
    return False


def _set_refresh_cookie(response: Response, refresh_token: str, request: Request | None = None) -> None:
    response.set_cookie(
        key="refresh_token",
        value=refresh_token,
        httponly=True,
        samesite="lax",
        secure=_is_cookie_secure(request),
        path="/auth/refresh",
        max_age=REFRESH_TOKEN_EXPIRE_HOURS * 3600,
    )


@router.post("/register", response_model=UsuarioOut, status_code=status.HTTP_201_CREATED)
async def register(
    dados: UsuarioCreate,
    request: Request,
    db: AsyncSession = Depends(get_db),
):
    total_usuarios = (await db.execute(select(func.count(Usuario.id_user)))).scalar() or 0

    if total_usuarios > 0:
        current_user = await get_current_user(request, db)
        if current_user.papel != "admin":
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Acesso restrito. Requer papel: admin",
            )
    else:
        dados = dados.model_copy(update={"papel": "admin"})

    if await get_usuario_by_email(db, dados.email):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Email já cadastrado",
        )

    return await criar_usuario(db, dados)


@router.post("/login")
async def login(
    dados: UsuarioLogin,
    request: Request,
    response: Response,
    db: AsyncSession = Depends(get_db),
):
    usuario = await get_usuario_by_email(db, dados.email)

    if not usuario or not verify_password(dados.senha, usuario.senha_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Email ou senha inválidos",
        )

    if usuario.ativo is False:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Usuário inativo",
        )

    access_token = create_access_token({
        "sub": str(usuario.id_user),
        "papel": usuario.papel,
        "nome": usuario.nome,
    })

    raw_refresh = secrets.token_hex(64)
    token_hash = hash_agent_key(raw_refresh)
    expira_em = (datetime.now(timezone.utc) + timedelta(hours=REFRESH_TOKEN_EXPIRE_HOURS)).replace(tzinfo=None)

    await criar_refresh_token(db, usuario.id_user, token_hash, expira_em)
    _set_refresh_cookie(response, raw_refresh, request)

    return {
        "access_token": access_token,
        "token_type": "bearer",
        "papel": usuario.papel,
        "nome": usuario.nome,
    }


@router.post("/refresh")
async def refresh(
    request: Request,
    response: Response,
    db: AsyncSession = Depends(get_db),
):
    raw_refresh = request.cookies.get("refresh_token")
    if not raw_refresh:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Refresh token ausente",
        )

    token_hash = hash_agent_key(raw_refresh)
    registro = await get_refresh_token(db, token_hash)

    agora = datetime.now(timezone.utc).replace(tzinfo=None)
    if not registro or registro.revogado or registro.expira_em <= agora:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Refresh token inválido ou expirado",
        )

    usuario = await get_usuario_by_id(db, registro.id_user)
    if not usuario or usuario.ativo is False:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Usuário inválido ou inativo",
        )

    await revogar_refresh_token(db, token_hash)

    novo_raw_refresh = secrets.token_hex(64)
    novo_hash = hash_agent_key(novo_raw_refresh)
    nova_expiracao = (datetime.now(timezone.utc) + timedelta(hours=REFRESH_TOKEN_EXPIRE_HOURS)).replace(tzinfo=None)

    await criar_refresh_token(db, usuario.id_user, novo_hash, nova_expiracao)
    _set_refresh_cookie(response, novo_raw_refresh, request)

    access_token = create_access_token({
        "sub": str(usuario.id_user),
        "papel": usuario.papel,
        "nome": usuario.nome,
    })

    return {
        "access_token": access_token,
        "token_type": "bearer",
        "papel": usuario.papel,
        "nome": usuario.nome,
    }


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
async def logout(
    request: Request,
    response: Response,
    db: AsyncSession = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    raw_refresh = request.cookies.get("refresh_token")
    if raw_refresh:
        token_hash = hash_agent_key(raw_refresh)
        registro = await get_refresh_token(db, token_hash)
        if registro and registro.id_user == current_user.id_user:
            await revogar_refresh_token(db, token_hash)

    response.set_cookie(
        key="refresh_token",
        value="",
        httponly=True,
        samesite="lax",
        secure=_is_cookie_secure(request),
        path="/auth/refresh",
        max_age=0,
    )
    response.status_code = status.HTTP_204_NO_CONTENT
    return response


@router.get("/me", response_model=UsuarioOut)
async def me(current_user: Usuario = Depends(get_current_user)):
    return current_user


@router.post("/agent-key", response_model=AgentKeyCreated, status_code=status.HTTP_201_CREATED)
async def gerar_agent_key(
    dados: AgentKeyCreate,
    db: AsyncSession = Depends(get_db),
    auth_cred: Usuario | str = Depends(require_bootstrap_or_admin),
):
    host = await get_host_by_id(db, dados.id_host)
    if not host:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Host não encontrado",
        )

    raw_key = secrets.token_hex(32)
    key_hash = hash_agent_key(raw_key)
    registro = await criar_agent_key(db, dados.id_host, key_hash)

    return AgentKeyCreated(
        id=registro.id,
        id_host=registro.id_host,
        criado_em=registro.criado_em,
        revogada=registro.revogada,
        api_key=raw_key,
    )


@router.get("/agent-key/{id_host}", response_model=list[AgentKeyOut])
async def listar_agent_keys(
    id_host: int,
    db: AsyncSession = Depends(get_db),
    current_user: Usuario = Depends(require_papel("admin")),
):
    return await get_agent_keys_by_host(db, id_host)


@router.delete("/agent-key/{id_host}", status_code=status.HTTP_204_NO_CONTENT)
async def revogar_keys_host(
    id_host: int,
    db: AsyncSession = Depends(get_db),
    current_user: Usuario = Depends(require_papel("admin")),
):
    await revogar_agent_keys_host(db, id_host)
    return Response(status_code=status.HTTP_204_NO_CONTENT)

