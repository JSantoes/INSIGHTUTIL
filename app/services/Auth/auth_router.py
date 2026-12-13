import os
import re
import secrets
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from pydantic import BaseModel, EmailStr, Field, field_validator
from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import (
    BootstrapContext,
    get_current_user,
    require_bootstrap_or_admin,
    require_papel,
)
from app.core.security import (
    create_access_token,
    hash_agent_key,
    hash_password,
    verify_password,
)
from app.core.security_middleware import get_client_ip
from app.core.tenant import assert_same_org, get_oracle_email, is_oracle, is_oracle_mode_enabled
from app.crud import auditoria as crud_auditoria
from app.crud import organizacoes as crud_orgs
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
from app.models.models import RefreshToken, Usuario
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


def _deve_ser_oraculo(total_usuarios: int, email_norm: str) -> bool:
    """
    Promove automaticamente para 'oraculo' quando ENABLE_ORACLE_MODE=true e:
    - é o primeiro usuário de um banco recém-criado (ex.: novo deploy no Render), ou
    - o e-mail corresponde à variável ORACLE_EMAIL configurada no ambiente.
    """
    if not is_oracle_mode_enabled():
        return False
    oracle_email = get_oracle_email()
    if oracle_email:
        return email_norm == oracle_email
    return total_usuarios == 0


async def sincronizar_papel_oraculo_usuario(db: AsyncSession, usuario: Usuario) -> bool:
    """
    Garante que o usuário configurado em ORACLE_EMAIL (ou o primeiro admin quando
    ORACLE_EMAIL não estiver definido e não houver nenhum oráculo) receba papel='oraculo'
    automaticamente no login/refresh, sem precisar de acesso ao Shell/SQL no Render.
    """
    if not is_oracle_mode_enabled() or usuario is None or usuario.papel == "oraculo":
        return False

    oracle_email = get_oracle_email()
    email_norm = (usuario.email or "").strip().lower()

    if oracle_email:
        if email_norm != oracle_email:
            return False
    else:
        total_oraculos = (
            await db.execute(select(func.count(Usuario.id_user)).where(Usuario.papel == "oraculo"))
        ).scalar() or 0
        if total_oraculos > 0:
            return False
        primeiro_admin_id = (
            await db.execute(
                select(func.min(Usuario.id_user)).where(Usuario.papel == "admin", Usuario.ativo.is_(True))
            )
        ).scalar()
        if primeiro_admin_id != usuario.id_user:
            return False

    usuario.papel = "oraculo"
    db.add(usuario)
    await db.flush()
    await db.refresh(usuario)
    return True

PASSWORD_LETTER_RE = re.compile(r"[A-Za-z]")
PASSWORD_DIGIT_RE = re.compile(r"\d")


class SignupInstanciaRequest(BaseModel):
    nome_organizacao: str = Field(min_length=2, max_length=120)
    nome: str = Field(min_length=2, max_length=100)
    email: EmailStr
    senha: str = Field(min_length=8, max_length=72)
    consentimento_lgpd: bool = Field(default=False)
    origem_instalacao: str = Field(default="web", max_length=60)

    @field_validator("senha")
    @classmethod
    def validar_forca_senha(cls, v: str) -> str:
        if not PASSWORD_LETTER_RE.search(v) or not PASSWORD_DIGIT_RE.search(v):
            raise ValueError("A senha deve ter no mínimo 8 caracteres, contendo letras e números.")
        return v


def _is_cookie_secure(request: Request | None = None) -> bool:
    if COOKIE_SECURE_ENV in ("true", "1", "yes"):
        return True
    if COOKIE_SECURE_ENV in ("false", "0", "no"):
        return False
    if request is not None:
        proto = request.headers.get("x-forwarded-proto") or request.url.scheme
        return proto == "https"
    return False


def _set_refresh_cookie(response: Response, refresh_token: str, request: Request | None = None) -> None:
    response.set_cookie(
        key="refresh_token",
        value=refresh_token,
        httponly=True,
        samesite="lax",
        secure=_is_cookie_secure(request),
        path="/auth",
        max_age=REFRESH_TOKEN_EXPIRE_HOURS * 3600,
    )


def _clear_refresh_cookies(response: Response, request: Request | None = None) -> None:
    secure_flag = _is_cookie_secure(request)
    for cookie_path in ("/auth", "/auth/refresh"):
        response.set_cookie(
            key="refresh_token",
            value="",
            httponly=True,
            samesite="lax",
            secure=secure_flag,
            path=cookie_path,
            max_age=0,
        )


@router.post("/signup-instancia", status_code=status.HTTP_201_CREATED)
async def signup_nova_instancia(
    dados: SignupInstanciaRequest,
    request: Request,
    response: Response,
    db: AsyncSession = Depends(get_db),
):
    """
    Auto-cadastro de nova Organização / Tutela com conta Admin própria.
    Exige aceite explícito da Política de Privacidade / LGPD e retorna a
    chave exclusiva de vínculo de agentes (enrollment_key) para conectar hosts.
    """
    if not dados.consentimento_lgpd:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="É obrigatório aceitar os Termos de Uso e a Política de Privacidade (LGPD) para criar a conta.",
        )

    email_norm = dados.email.strip().lower()
    if await get_usuario_by_email(db, email_norm):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Este e-mail já está cadastrado.",
        )

    total_usuarios = (await db.execute(select(func.count(Usuario.id_user)))).scalar() or 0
    papel_inicial = "oraculo" if _deve_ser_oraculo(total_usuarios, email_norm) else "admin"

    org, raw_enrollment_key = await crud_orgs.criar_organizacao(
        db,
        nome=dados.nome_organizacao,
        origem_instalacao=dados.origem_instalacao,
    )

    novo_admin = Usuario(
        id_org=org.id_org,
        nome=dados.nome.strip(),
        email=email_norm,
        senha_hash=hash_password(dados.senha),
        papel=papel_inicial,
        ativo=True,
        consentimento_lgpd=True,
        consentimento_lgpd_em=datetime.now(),
        versao_termos="1.0",
    )
    db.add(novo_admin)
    await db.flush()
    await db.refresh(novo_admin)

    access_token = create_access_token({
        "sub": str(novo_admin.id_user),
        "papel": novo_admin.papel,
        "nome": novo_admin.nome,
        "id_org": novo_admin.id_org,
    })
    raw_refresh = secrets.token_hex(64)
    expira_em = (datetime.now(timezone.utc) + timedelta(hours=REFRESH_TOKEN_EXPIRE_HOURS)).replace(tzinfo=None)
    await criar_refresh_token(db, novo_admin.id_user, hash_agent_key(raw_refresh), expira_em)
    _set_refresh_cookie(response, raw_refresh, request)

    await crud_auditoria.registrar_auditoria(
        db,
        acao="auth.signup_instancia",
        id_org=org.id_org,
        id_user=novo_admin.id_user,
        recurso=f"organizacao:{org.id_org}",
        detalhes=f"Nova organização '{org.nome}' criada por {email_norm} (LGPD aceito).",
        ip_origem=get_client_ip(request),
    )

    return {
        "access_token": access_token,
        "token_type": "bearer",
        "papel": novo_admin.papel,
        "nome": novo_admin.nome,
        "id_org": org.id_org,
        "organizacao_nome": org.nome,
        "enrollment_key": raw_enrollment_key,
        "enrollment_key_prefix": org.enrollment_key_prefix,
    }


@router.post("/register", response_model=UsuarioOut, status_code=status.HTTP_201_CREATED)
async def register(
    dados: UsuarioCreate,
    request: Request,
    db: AsyncSession = Depends(get_db),
):
    total_usuarios = (await db.execute(select(func.count(Usuario.id_user)))).scalar() or 0
    id_org_alvo = None

    if total_usuarios > 0:
        current_user = await get_current_user(request, db)
        if current_user.papel != "admin" and not is_oracle(current_user):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Acesso restrito. Requer papel: admin",
            )
        id_org_alvo = current_user.id_org
    else:
        email_norm = dados.email.strip().lower()
        papel_inicial = "oraculo" if _deve_ser_oraculo(0, email_norm) else "admin"
        dados = dados.model_copy(update={"papel": papel_inicial})
        org_padrao = await crud_orgs.get_organizacao_padrao(db)
        if not org_padrao:
            org_padrao, _ = await crud_orgs.criar_organizacao(db, "Instância Principal", "web")
        id_org_alvo = org_padrao.id_org

    if await get_usuario_by_email(db, dados.email.strip().lower()):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Email já cadastrado",
        )

    usuario = await criar_usuario(db, dados)
    usuario.id_org = id_org_alvo
    db.add(usuario)
    await db.flush()
    await db.refresh(usuario)
    return usuario


@router.post("/login")
async def login(
    dados: UsuarioLogin,
    request: Request,
    response: Response,
    db: AsyncSession = Depends(get_db),
):
    email_norm = dados.email.strip().lower()
    usuario = await get_usuario_by_email(db, email_norm)

    if not usuario or not verify_password(dados.senha, usuario.senha_hash):
        await crud_auditoria.registrar_auditoria(
            db,
            acao="auth.login_falha",
            id_org=usuario.id_org if usuario else None,
            id_user=usuario.id_user if usuario else None,
            recurso="auth/login",
            detalhes=f"Tentativa de login inválida para '{email_norm}'.",
            ip_origem=get_client_ip(request),
        )
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Email ou senha inválidos",
        )

    if usuario.ativo is False:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Usuário inativo",
        )

    await sincronizar_papel_oraculo_usuario(db, usuario)

    access_token = create_access_token({
        "sub": str(usuario.id_user),
        "papel": usuario.papel,
        "nome": usuario.nome,
        "id_org": usuario.id_org,
    })

    raw_refresh = secrets.token_hex(64)
    token_hash = hash_agent_key(raw_refresh)
    expira_em = (datetime.now(timezone.utc) + timedelta(hours=REFRESH_TOKEN_EXPIRE_HOURS)).replace(tzinfo=None)

    await criar_refresh_token(db, usuario.id_user, token_hash, expira_em)
    _set_refresh_cookie(response, raw_refresh, request)

    await crud_auditoria.registrar_auditoria(
        db,
        acao="auth.login_sucesso",
        id_org=usuario.id_org,
        id_user=usuario.id_user,
        recurso="auth/login",
        detalhes=f"Login realizado ({usuario.papel}).",
        ip_origem=get_client_ip(request),
    )

    return {
        "access_token": access_token,
        "token_type": "bearer",
        "papel": usuario.papel,
        "nome": usuario.nome,
        "id_org": usuario.id_org,
        "consentimento_lgpd": usuario.consentimento_lgpd,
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

    await sincronizar_papel_oraculo_usuario(db, usuario)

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
        "id_org": usuario.id_org,
    })

    return {
        "access_token": access_token,
        "token_type": "bearer",
        "papel": usuario.papel,
        "nome": usuario.nome,
        "id_org": usuario.id_org,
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

    _clear_refresh_cookies(response, request)
    response.status_code = status.HTTP_204_NO_CONTENT
    return response


@router.post("/logout-all")
async def logout_todas_sessoes(
    request: Request,
    response: Response,
    db: AsyncSession = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    """Revoga todas as sessões ativas do usuário (OWASP A07)."""
    await db.execute(
        update(RefreshToken)
        .where(RefreshToken.id_user == current_user.id_user, RefreshToken.revogado.is_(False))
        .values(revogado=True)
    )
    await crud_auditoria.registrar_auditoria(
        db,
        acao="auth.logout_all",
        id_org=current_user.id_org,
        id_user=current_user.id_user,
        recurso="auth/logout-all",
        detalhes="Todas as sessões revogadas pelo titular.",
        ip_origem=get_client_ip(request),
    )
    _clear_refresh_cookies(response, request)
    return {"status": "ok", "mensagem": "Todas as sessões foram encerradas."}


@router.get("/me", response_model=UsuarioOut)
async def me(current_user: Usuario = Depends(get_current_user)):
    return current_user


@router.post("/agent-key", response_model=AgentKeyCreated, status_code=status.HTTP_201_CREATED)
async def gerar_agent_key(
    dados: AgentKeyCreate,
    db: AsyncSession = Depends(get_db),
    auth_cred: Usuario | BootstrapContext = Depends(require_bootstrap_or_admin),
):
    host = await get_host_by_id(db, dados.id_host)
    if not host:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Host não encontrado",
        )

    if isinstance(auth_cred, Usuario):
        assert_same_org(auth_cred, host.id_org, "Host")
    elif isinstance(auth_cred, BootstrapContext) and auth_cred.id_org is not None and host.id_org is not None:
        if not auth_cred.is_global and host.id_org != auth_cred.id_org:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Chave de organização não autorizada para este host",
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
    host = await get_host_by_id(db, id_host)
    if not host:
        raise HTTPException(status_code=404, detail="Host não encontrado")
    assert_same_org(current_user, host.id_org, "Host")
    return await get_agent_keys_by_host(db, id_host)


@router.delete("/agent-key/{id_host}", status_code=status.HTTP_204_NO_CONTENT)
async def revogar_keys_host(
    id_host: int,
    db: AsyncSession = Depends(get_db),
    current_user: Usuario = Depends(require_papel("admin")),
):
    host = await get_host_by_id(db, id_host)
    if not host:
        raise HTTPException(status_code=404, detail="Host não encontrado")
    assert_same_org(current_user, host.id_org, "Host")
    await revogar_agent_keys_host(db, id_host)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
