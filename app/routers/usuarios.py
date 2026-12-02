"""
InsightUtil — Gestão de Usuários da Organização (Tutela) e Chave de Vínculo de Agentes

Permite que cada Admin de instância:
- Crie e gerencie sub-usuários (analista, operador, admin) estritamente na sua organização
- Gere / rotacione a Chave de Vínculo (enrollment_key) para conectar agentes Windows
  diretamente sob sua tutela, sem acesso a dados de outras organizações.
"""

import re
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from pydantic import BaseModel, EmailStr, Field, field_validator
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import get_current_user, require_papel
from app.core.security import hash_password
from app.core.security_middleware import get_client_ip
from app.core.tenant import assert_same_org, is_oracle, resolve_org_scope
from app.crud import auditoria as crud_auditoria
from app.crud import organizacoes as crud_orgs
from app.crud import usuarios as crud_usuarios
from app.models.models import Host, Usuario
from app.services.database import get_db

router = APIRouter(prefix="/api/v1/usuarios", tags=["Usuários & Tutela"])

PASSWORD_LETTER_RE = re.compile(r"[A-Za-z]")
PASSWORD_DIGIT_RE = re.compile(r"\d")


class SubUsuarioCreate(BaseModel):
    nome: str = Field(min_length=2, max_length=100)
    email: EmailStr
    senha: str = Field(min_length=8, max_length=72)
    papel: Literal["admin", "analista", "operador"] = "operador"

    @field_validator("senha")
    @classmethod
    def validar_forca_senha(cls, v: str) -> str:
        if not PASSWORD_LETTER_RE.search(v) or not PASSWORD_DIGIT_RE.search(v):
            raise ValueError("A senha deve conter pelo menos 8 caracteres, incluindo letras e números.")
        return v


class SubUsuarioUpdate(BaseModel):
    nome: str | None = Field(default=None, min_length=2, max_length=100)
    papel: Literal["admin", "analista", "operador"] | None = None
    ativo: bool | None = None


@router.get("/organizacao")
async def obter_minha_organizacao(
    db: AsyncSession = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    if current_user.id_org is None:
        return {"id_org": None, "nome": "Sem organização", "total_hosts": 0}

    org = await crud_orgs.get_organizacao_by_id(db, current_user.id_org)
    if not org:
        raise HTTPException(status_code=404, detail="Organização não encontrada")

    total_hosts = (
        await db.execute(select(func.count(Host.id_host)).where(Host.id_org == org.id_org))
    ).scalar() or 0
    total_usuarios = (
        await db.execute(select(func.count(Usuario.id_user)).where(Usuario.id_org == org.id_org))
    ).scalar() or 0

    return {
        "id_org": org.id_org,
        "nome": org.nome,
        "slug": org.slug,
        "origem_instalacao": org.origem_instalacao,
        "versao_app": org.versao_app,
        "enrollment_key_configurada": bool(org.enrollment_key_hash),
        "enrollment_key_prefix": org.enrollment_key_prefix,
        "total_hosts": int(total_hosts),
        "total_usuarios": int(total_usuarios),
        "criado_em": org.criado_em,
    }


@router.post("/organizacao/rotacionar-chave")
async def rotacionar_chave_vinculo(
    request: Request,
    db: AsyncSession = Depends(get_db),
    current_user: Usuario = Depends(require_papel("admin", "oraculo")),
):
    """
    Gera ou rotaciona a chave exclusiva de vínculo de agentes da organização.
    A chave em texto claro é retornada UMA ÚNICA VEZ; apenas o hash SHA-256 é salvo.
    """
    if current_user.id_org is None:
        raise HTTPException(status_code=422, detail="Usuário não está vinculado a uma organização.")

    org = await crud_orgs.get_organizacao_by_id(db, current_user.id_org)
    if not org:
        raise HTTPException(status_code=404, detail="Organização não encontrada.")

    raw_key = await crud_orgs.rotacionar_enrollment_key(db, org)

    await crud_auditoria.registrar_auditoria(
        db,
        acao="organizacao.rotacionar_chave_agente",
        id_org=org.id_org,
        id_user=current_user.id_user,
        recurso=f"organizacao:{org.id_org}",
        detalhes=f"Chave de vínculo de agentes rotacionada ({org.enrollment_key_prefix}).",
        ip_origem=get_client_ip(request),
    )

    return {
        "id_org": org.id_org,
        "nome": org.nome,
        "enrollment_key": raw_key,
        "enrollment_key_prefix": org.enrollment_key_prefix,
        "aviso": "Guarde esta chave com segurança. Por proteção OWASP, ela é exibida apenas uma vez.",
    }


@router.get("/")
async def listar_usuarios_organizacao(
    id_org: int | None = Query(None),
    db: AsyncSession = Depends(get_db),
    current_user: Usuario = Depends(require_papel("admin", "oraculo")),
):
    org_scope = resolve_org_scope(current_user, id_org)
    stmt = select(Usuario).order_by(Usuario.id_user.asc())
    if org_scope is not None:
        stmt = stmt.where(Usuario.id_org == org_scope)
    usuarios = (await db.execute(stmt)).scalars().all()
    return [
        {
            "id_user": u.id_user,
            "id_org": u.id_org,
            "nome": u.nome,
            "email": u.email,
            "papel": u.papel,
            "ativo": u.ativo,
            "consentimento_lgpd": u.consentimento_lgpd,
            "criado_em": u.criado_em,
        }
        for u in usuarios
    ]


@router.post("/", status_code=status.HTTP_201_CREATED)
async def criar_sub_usuario(
    dados: SubUsuarioCreate,
    request: Request,
    db: AsyncSession = Depends(get_db),
    current_user: Usuario = Depends(require_papel("admin", "oraculo")),
):
    """Cria um usuário vinculado à organização do admin logado (sem nunca permitir escalar para oraculo)."""
    email_norm = dados.email.strip().lower()
    if await crud_usuarios.get_usuario_by_email(db, email_norm):
        raise HTTPException(status_code=409, detail="Este e-mail já está cadastrado.")

    novo = Usuario(
        id_org=current_user.id_org,
        nome=dados.nome.strip(),
        email=email_norm,
        senha_hash=hash_password(dados.senha),
        papel=dados.papel,
        ativo=True,
        consentimento_lgpd=False,
    )
    db.add(novo)
    await db.flush()
    await db.refresh(novo)

    await crud_auditoria.registrar_auditoria(
        db,
        acao="usuario.criar_sub_usuario",
        id_org=current_user.id_org,
        id_user=current_user.id_user,
        recurso=f"usuario:{novo.id_user}",
        detalhes=f"Criado sub-usuário {novo.email} com papel '{novo.papel}'.",
        ip_origem=get_client_ip(request),
    )

    return {
        "id_user": novo.id_user,
        "id_org": novo.id_org,
        "nome": novo.nome,
        "email": novo.email,
        "papel": novo.papel,
        "ativo": novo.ativo,
        "criado_em": novo.criado_em,
    }


@router.patch("/{id_user}")
async def atualizar_sub_usuario(
    id_user: int,
    dados: SubUsuarioUpdate,
    request: Request,
    db: AsyncSession = Depends(get_db),
    current_user: Usuario = Depends(require_papel("admin", "oraculo")),
):
    alvo = await crud_usuarios.get_usuario_by_id(db, id_user)
    if not alvo:
        raise HTTPException(status_code=404, detail="Usuário não encontrado")

    assert_same_org(current_user, alvo.id_org, "Usuário")

    if alvo.papel == "oraculo" and not is_oracle(current_user):
        raise HTTPException(status_code=403, detail="Não é permitido alterar o usuário Oráculo.")
    if alvo.id_user == current_user.id_user and dados.ativo is False:
        raise HTTPException(status_code=422, detail="Não é possível desativar a própria conta por aqui.")

    if dados.nome is not None:
        alvo.nome = dados.nome.strip()
    if dados.papel is not None and alvo.papel != "oraculo":
        alvo.papel = dados.papel
    if dados.ativo is not None:
        alvo.ativo = dados.ativo

    db.add(alvo)
    await db.flush()
    await db.refresh(alvo)

    await crud_auditoria.registrar_auditoria(
        db,
        acao="usuario.atualizar",
        id_org=current_user.id_org,
        id_user=current_user.id_user,
        recurso=f"usuario:{alvo.id_user}",
        detalhes=f"Atualizado {alvo.email} (papel={alvo.papel}, ativo={alvo.ativo}).",
        ip_origem=get_client_ip(request),
    )

    return {
        "id_user": alvo.id_user,
        "id_org": alvo.id_org,
        "nome": alvo.nome,
        "email": alvo.email,
        "papel": alvo.papel,
        "ativo": alvo.ativo,
        "criado_em": alvo.criado_em,
    }
