"""
InsightUtil — Serviço de Autenticação

Responsável por:
- Hash e verificação de senhas (bcrypt)
- Geração e validação de JWT (access token)
- Geração e rotação de refresh tokens
- Dependências FastAPI: get_current_user, require_papel

Variáveis de ambiente necessárias (.env):
    SECRET_KEY                   — chave de assinatura JWT
    ACCESS_TOKEN_EXPIRE_MINUTES  — padrão: 30
    REFRESH_TOKEN_EXPIRE_HOURS   — padrão: 8
"""

import os
import secrets
from datetime import datetime, timedelta
from typing import Optional

from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from jose import JWTError, jwt
from passlib.context import CryptContext
from sqlalchemy.orm import Session

from app.models.models import RefreshToken, Usuario
from app.services.database import get_db

# ---------------------------------------------------------------------------
# Configuração — lida do ambiente
# ---------------------------------------------------------------------------

SECRET_KEY: str = os.getenv("SECRET_KEY", "")
ALGORITHM: str = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES: int = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", 30))
REFRESH_TOKEN_EXPIRE_HOURS: int = int(os.getenv("REFRESH_TOKEN_EXPIRE_HOURS", 8))

if not SECRET_KEY:
    raise RuntimeError(
        "SECRET_KEY não configurada. "
        "Gere uma com: python -c \"import secrets; print(secrets.token_hex(32))\" "
        "e adicione ao arquivo .env"
    )

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login")


# ---------------------------------------------------------------------------
# Senha
# ---------------------------------------------------------------------------

def hash_password(password: str) -> str:
    """Gera hash bcrypt da senha."""
    return pwd_context.hash(password)


def verify_password(plain: str, hashed: str) -> bool:
    """Verifica se a senha plana corresponde ao hash."""
    return pwd_context.verify(plain, hashed)


# ---------------------------------------------------------------------------
# Access Token (JWT)
# ---------------------------------------------------------------------------

def create_access_token(data: dict) -> str:
    """
    Gera um JWT de curta duração.
    Inclui 'sub' (id_user) e 'papel' no payload.
    """
    payload = data.copy()
    expire = datetime.utcnow() + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    payload.update({"exp": expire})
    return jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)


def verify_access_token(token: str) -> Optional[dict]:
    """
    Valida e decodifica o JWT.
    Retorna o payload ou None se inválido/expirado.
    """
    try:
        return jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
    except JWTError:
        return None


# ---------------------------------------------------------------------------
# Refresh Token
# ---------------------------------------------------------------------------

def create_refresh_token(id_user: int, db: Session) -> str:
    """
    Gera um refresh token criptograficamente seguro e persiste no banco.
    Retorna o token em texto plano para envio ao cliente.
    """
    token = secrets.token_hex(64)
    expire = datetime.utcnow() + timedelta(hours=REFRESH_TOKEN_EXPIRE_HOURS)

    registro = RefreshToken(
        id_user=id_user,
        token=token,
        expira_em=expire,
    )
    db.add(registro)
    db.flush()
    return token


# ---------------------------------------------------------------------------
# Dependências FastAPI
# ---------------------------------------------------------------------------

def get_current_user(
    token: str = Depends(oauth2_scheme),
    db: Session = Depends(get_db),
) -> Usuario:
    """
    Dependência que valida o access token e retorna o usuário autenticado.

    Uso:
        @router.get("/rota")
        def rota(current_user: Usuario = Depends(get_current_user)):
            ...
    """
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Token inválido ou expirado",
        headers={"WWW-Authenticate": "Bearer"},
    )

    payload = verify_access_token(token)
    if not payload:
        raise credentials_exception

    id_user = payload.get("sub")
    if not id_user:
        raise credentials_exception

    usuario = db.query(Usuario).filter(Usuario.id_user == int(id_user)).first()
    if not usuario:
        raise credentials_exception

    return usuario


def require_papel(*papeis: str):
    """
    Dependência que restringe acesso por papel do usuário.

    Uso:
        # Só admin
        @router.get("/rota", dependencies=[Depends(require_papel("admin"))])

        # Admin ou analista
        @router.get("/rota", dependencies=[Depends(require_papel("admin", "analista"))])

        # Captura o usuário autenticado
        @router.get("/rota")
        def rota(current_user: Usuario = Depends(require_papel("admin"))):
            ...
    """
    def dependency(current_user: Usuario = Depends(get_current_user)) -> Usuario:
        if current_user.papel not in papeis:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Acesso restrito. Requer papel: {', '.join(papeis)}",
            )
        return current_user
    return dependency
