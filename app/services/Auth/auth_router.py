"""
InsightUtil — Router de Autenticação

Endpoints:
    POST /auth/register  — Cadastro de novo usuário
    POST /auth/login     — Login, retorna access + refresh token
    POST /auth/refresh   — Renova access token via refresh token (com rotação)
    POST /auth/logout    — Revoga refresh token (logout real)
    GET  /auth/me        — Dados do usuário autenticado
"""

from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.models.models import RefreshToken, Usuario
from app.schemas import (
    RefreshRequest,
    TokenResponse,
    UsuarioCreate,
    UsuarioLogin,
    UsuarioOut,
)
from app.services.Auth.auth_service import (
    create_access_token,
    create_refresh_token,
    get_current_user,
    hash_password,
    verify_password,
)
from app.services.database import get_db

router = APIRouter(prefix="/auth", tags=["Autenticação"])


@router.post("/register", response_model=UsuarioOut, status_code=status.HTTP_201_CREATED)
def register(dados: UsuarioCreate, db: Session = Depends(get_db)):
    """
    Cadastra um novo usuário.
    Retorna 409 se o email já estiver em uso.
    """
    if db.query(Usuario).filter(Usuario.email == dados.email).first():
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Email já cadastrado",
        )

    usuario = Usuario(
        nome=dados.nome,
        email=dados.email,
        senha_hash=hash_password(dados.senha),
        papel=dados.papel,
    )
    db.add(usuario)
    db.flush()
    return usuario


@router.post("/login", response_model=TokenResponse)
def login(dados: UsuarioLogin, db: Session = Depends(get_db)):
    """
    Autentica o usuário com email e senha.
    Retorna access token (30min) e refresh token (8h).
    Erro genérico intencional — não revela se é email ou senha inválido.
    """
    usuario = db.query(Usuario).filter(Usuario.email == dados.email).first()

    if not usuario or not verify_password(dados.senha, usuario.senha_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Email ou senha inválidos",
        )

    access_token = create_access_token({
        "sub": str(usuario.id_user),
        "papel": usuario.papel,
    })
    refresh_token = create_refresh_token(usuario.id_user, db)

    return TokenResponse(
        access_token=access_token,
        refresh_token=refresh_token,
        token_type="bearer",
    )


@router.post("/refresh", response_model=TokenResponse)
def refresh(dados: RefreshRequest, db: Session = Depends(get_db)):
    """
    Renova o access token usando o refresh token.
    Aplica rotação: o refresh token atual é revogado e um novo é gerado.
    Isso garante que refresh tokens usados não possam ser reutilizados.
    """
    registro = (
        db.query(RefreshToken)
        .filter(
            RefreshToken.token == dados.refresh_token,
            RefreshToken.revogado == False,
            RefreshToken.expira_em > datetime.utcnow(),
        )
        .first()
    )

    if not registro:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Refresh token inválido ou expirado",
        )

    # Rotação: revoga o token atual antes de gerar o novo
    registro.revogado = True
    db.flush()

    usuario = db.query(Usuario).filter(Usuario.id_user == registro.id_user).first()

    access_token = create_access_token({
        "sub": str(usuario.id_user),
        "papel": usuario.papel,
    })
    novo_refresh_token = create_refresh_token(usuario.id_user, db)

    return TokenResponse(
        access_token=access_token,
        refresh_token=novo_refresh_token,
        token_type="bearer",
    )


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(
    dados: RefreshRequest,
    db: Session = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    """
    Revoga o refresh token do usuário autenticado.
    O access token ainda é válido até expirar (30min) — comportamento esperado do JWT.
    """
    registro = (
        db.query(RefreshToken)
        .filter(
            RefreshToken.token == dados.refresh_token,
            RefreshToken.id_user == current_user.id_user,
        )
        .first()
    )

    if registro:
        registro.revogado = True


@router.get("/me", response_model=UsuarioOut)
def me(current_user: Usuario = Depends(get_current_user)):
    """Retorna os dados do usuário autenticado."""
    return current_user
