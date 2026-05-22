"""
InsightUtil — Serviço de Banco de Dados (Async)

DATABASE_URL deve usar o driver asyncpg:
    postgresql+asyncpg://user:senha@host:5432/insightutil
"""

import logging
import os

from dotenv import load_dotenv
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.orm import sessionmaker

load_dotenv()

logger = logging.getLogger(__name__)

# ── Validação obrigatória ──────────────────────────────────────────────────
DATABASE_URL = os.getenv("DATABASE_URL")

if not DATABASE_URL:
    raise RuntimeError(
        "DATABASE_URL não definida. Configure o arquivo .env antes de iniciar."
    )

if "asyncpg" not in DATABASE_URL:
    raise RuntimeError(
        "DATABASE_URL deve usar o driver asyncpg. "
        "Exemplo: postgresql+asyncpg://user:senha@localhost:5432/insightutil"
    )

# ── Engine ─────────────────────────────────────────────────────────────────
engine = create_async_engine(
    DATABASE_URL,
    echo=os.getenv("SQL_ECHO", "false").lower() == "true",
    pool_size=5,
    max_overflow=10,
    pool_pre_ping=True,
    pool_recycle=1800,
    connect_args={"command_timeout": 30},
)

AsyncSessionLocal = sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
)


# ── Dependência FastAPI ────────────────────────────────────────────────────
async def get_db():
    """
    Dependência FastAPI. Uso: db: AsyncSession = Depends(get_db)

    Commit automático ao fim do request bem-sucedido.
    Routers NÃO devem chamar db.commit() diretamente.
    """
    async with AsyncSessionLocal() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise


# ── Health check ───────────────────────────────────────────────────────────
async def check_db_connection() -> bool:
    """Verifica conectividade. Usado no lifespan do main.py."""
    try:
        async with engine.connect() as conn:
            await conn.execute(text("SELECT 1"))
        return True
    except Exception as e:
        logger.error("Falha no health check do banco: %s", e)
        return False
