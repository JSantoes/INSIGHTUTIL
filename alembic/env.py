"""
InsightUtil — Alembic Environment

Suporte a:
- TimescaleDB: garante extensão antes de qualquer migração
- DATABASE_URL via variável de ambiente
- Autogenerate via modelos SQLAlchemy
- Filtragem de tabelas internas do TimescaleDB
"""

import os
import sys
from logging.config import fileConfig
from pathlib import Path
from dotenv import load_dotenv

from alembic import context
from sqlalchemy import engine_from_config, pool, text

# Adiciona raiz do projeto ao path para importar os modelos (em modo dev)
if not getattr(sys, "frozen", False):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

# Carrega variáveis de ambiente do .env (suporta dev e instância MSI congelada)
from app.core.runtime_paths import load_app_env  # noqa: E402

load_app_env()
load_dotenv(encoding='utf-8')

from app.models.models import Base  # noqa: E402

config = context.config

# Permite sobrescrever a URL pelo ambiente (dev/homolog/prod/Render)
db_url = os.getenv("DATABASE_URL", "").strip().strip('"\'')
if db_url:
    if db_url.startswith("postgres://"):
        db_url = "postgresql+psycopg2://" + db_url[len("postgres://"):]
    elif db_url.startswith("postgresql://") and "+psycopg2" not in db_url and "+asyncpg" not in db_url:
        db_url = "postgresql+psycopg2://" + db_url[len("postgresql://"):]
    elif "asyncpg" in db_url:
        db_url = db_url.replace("asyncpg", "psycopg2")
    config.set_main_option("sqlalchemy.url", db_url)
    print(f"[Alembic] DATABASE_URL configurada (host ocultado por segurança).")

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

target_metadata = Base.metadata

# Prefixos de tabelas internas do TimescaleDB — ignoradas pelo autogenerate
TIMESCALE_IGNORE_SCHEMAS = {"_timescaledb_catalog", "_timescaledb_internal"}
TIMESCALE_IGNORE_PREFIXES = ("_hyper_", "_compressed_hypertable_", "_dist_hyper_")


def include_object(object, name, type_, reflected, compare_to):
    if type_ == "schema" and name in TIMESCALE_IGNORE_SCHEMAS:
        return False
    if type_ == "table":
        schema = getattr(object, "schema", None)
        if schema in TIMESCALE_IGNORE_SCHEMAS:
            return False
        if any(name.startswith(p) for p in TIMESCALE_IGNORE_PREFIXES):
            return False
    return True


def run_migrations_offline() -> None:
    url = config.get_main_option("sqlalchemy.url")
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        as_sql=True,
        dialect_opts={"paramstyle": "named"},
        include_object=include_object,
        compare_type=True,
        compare_server_default=True,
    )
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    connectable = engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )
    with connectable.connect() as connection:
        # Tenta habilitar TimescaleDB (em provedores sem a extensão, continua com PostgreSQL padrão)
        try:
            connection.execute(text("CREATE EXTENSION IF NOT EXISTS timescaledb CASCADE"))
            connection.commit()
        except Exception as exc:
            connection.rollback()
            print(f"[Alembic] Aviso: extensão TimescaleDB indisponível ({exc}). Seguindo com PostgreSQL padrão.")

        context.configure(
            connection=connection,
            target_metadata=target_metadata,
            include_object=include_object,
            compare_type=True,
            compare_server_default=True,
        )
        with context.begin_transaction():
            context.run_migrations()


# Detecta se é um comando 'stamp' (não precisa conectar ao banco)
is_stamp_command = 'stamp' in sys.argv

if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
