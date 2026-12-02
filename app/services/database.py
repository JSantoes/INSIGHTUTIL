"""
InsightUtil — Serviço de Banco de Dados (Async)

Aceita tanto `postgresql+asyncpg://...` quanto URLs padrão do Render
(`postgres://...` ou `postgresql://...`), normalizando automaticamente para asyncpg.
"""

import logging
import os

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.orm import sessionmaker

from app.core.runtime_paths import load_app_env

load_app_env()

logger = logging.getLogger(__name__)


def _normalizar_database_url(raw_url: str) -> str:
    url = (raw_url or "").strip().strip('"').strip("'")
    if not url:
        raise RuntimeError(
            "DATABASE_URL não definida. Configure o arquivo .env antes de iniciar."
        )
    if url.startswith("postgres://"):
        url = "postgresql+asyncpg://" + url[len("postgres://"):]
    elif url.startswith("postgresql://") and "+asyncpg" not in url:
        url = "postgresql+asyncpg://" + url[len("postgresql://"):]
    elif url.startswith("postgresql+psycopg2://"):
        url = "postgresql+asyncpg://" + url[len("postgresql+psycopg2://"):]

    if "asyncpg" not in url:
        raise RuntimeError(
            "DATABASE_URL deve usar PostgreSQL/asyncpg. "
            "Exemplo: postgresql+asyncpg://user:senha@localhost:5432/insightutil"
        )
    return url


DATABASE_URL = _normalizar_database_url(os.getenv("DATABASE_URL", ""))
POOL_SIZE = int(os.getenv("DB_POOL_SIZE", "8"))
MAX_OVERFLOW = int(os.getenv("DB_MAX_OVERFLOW", "16"))

engine = create_async_engine(
    DATABASE_URL,
    echo=os.getenv("SQL_ECHO", "false").lower() == "true",
    pool_size=POOL_SIZE,
    max_overflow=MAX_OVERFLOW,
    pool_pre_ping=True,
    pool_recycle=1800,
    connect_args={"command_timeout": 30},
)

AsyncSessionLocal = sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
)


async def get_db():
    """
    Dependência FastAPI. Commit automático ao fim do request bem-sucedido.
    """
    async with AsyncSessionLocal() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise


async def check_db_connection() -> bool:
    """Verifica conectividade. Usado no lifespan do main.py."""
    try:
        async with engine.connect() as conn:
            await conn.execute(text("SELECT 1"))
        return True
    except Exception as e:
        logger.error("Falha no health check do banco: %s", e)
        return False
