# ===========================================================================
# ADIÇÕES AO app/models/schemas.py
# Adicione esses schemas ao final do arquivo existente
# Adicione também ao topo: from pydantic import BaseModel, EmailStr, field_validator
# Instale: pip install "pydantic[email]"
# ===========================================================================

from pydantic import BaseModel, EmailStr, field_validator


class UsuarioCreate(BaseModel):
    nome: str
    email: EmailStr
    senha: str
    papel: str = "viewer"

    @field_validator("senha")
    @classmethod
    def senha_minima(cls, v: str) -> str:
        if len(v) < 8:
            raise ValueError("Senha deve ter no mínimo 8 caracteres")
        return v

    @field_validator("papel")
    @classmethod
    def papel_valido(cls, v: str) -> str:
        papeis_validos = {"admin", "analista", "viewer"}
        if v not in papeis_validos:
            raise ValueError(f"Papel inválido. Use: {', '.join(papeis_validos)}")
        return v


class UsuarioLogin(BaseModel):
    email: EmailStr
    senha: str


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"


class RefreshRequest(BaseModel):
    refresh_token: str


class UsuarioOut(BaseModel):
    id_user: int
    nome: str
    email: str
    papel: str

    model_config = {"from_attributes": True}


# ===========================================================================
# ADIÇÕES AO app/models/models.py
# 1. Adicione este import no topo (já deve ter os outros):
#       from sqlalchemy import (..., String)  # String já existe
#
# 2. Adicione o modelo RefreshToken após o modelo Usuario
#
# 3. No modelo Usuario, adicione o relacionamento:
#       refresh_tokens = relationship("RefreshToken", back_populates="usuario",
#                                     cascade="all, delete-orphan")
# ===========================================================================

# Modelo a adicionar em models.py:
"""
class RefreshToken(Base):
    __tablename__ = "refresh_tokens"

    id        = Column(Integer,     primary_key=True, autoincrement=True)
    id_user   = Column(Integer,
                       ForeignKey("usuarios.id_user", ondelete="CASCADE"),
                       nullable=False)
    token     = Column(String(500), nullable=False, unique=True)
    expira_em = Column(DateTime,    nullable=False)
    criado_em = Column(DateTime,    nullable=False, server_default=text("now()"))
    revogado  = Column(Boolean,     nullable=False, server_default=text("false"))

    usuario = relationship("Usuario", back_populates="refresh_tokens")

    def __repr__(self):
        return f"<RefreshToken id={self.id} user={self.id_user} revogado={self.revogado}>"
"""


# ===========================================================================
# ADIÇÕES AO app/main.py
# Adicione estas linhas onde os outros routers são registrados:
# ===========================================================================

"""
from app.routers.auth import router as auth_router
app.include_router(auth_router)
"""


# ===========================================================================
# ARQUIVO .env (criar na raiz do projeto)
# Gere o SECRET_KEY com: python -c "import secrets; print(secrets.token_hex(32))"
# ===========================================================================

"""
DATABASE_URL=postgresql+psycopg2://postgres:SUA_SENHA@localhost:5432/insightutil
SECRET_KEY=COLE_AQUI_O_TOKEN_GERADO
ACCESS_TOKEN_EXPIRE_MINUTES=30
REFRESH_TOKEN_EXPIRE_HOURS=8
SQL_ECHO=false
"""


# ===========================================================================
# ADIÇÕES AO requirements.txt
# ===========================================================================

"""
python-jose[cryptography]
passlib[bcrypt]
python-dotenv
pydantic[email]
"""


# ===========================================================================
# CARREGAR .env — adicione ao topo do app/main.py (primeira coisa a rodar)
# ===========================================================================

"""
from dotenv import load_dotenv
load_dotenv()
"""
