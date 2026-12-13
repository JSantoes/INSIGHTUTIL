"""Schema baseline InsightUtil v0.0.1

Representa o schema completo já existente no banco de produção/dev.

Para ambientes que já têm o schema aplicado:
    alembic stamp 0001

Para novos ambientes (banco zerado):
    alembic upgrade head

Revision ID: 0001
Revises: —
Create Date: 2026-05-11
"""

from typing import Sequence, Union

import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import INET
from sqlalchemy.dialects.postgresql import ENUM as PgEnum
from alembic import op

revision: str = "0001"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

# ------------------------------------------------------------------
# PgEnum — tipos já existentes no banco, create_type=False
# Definidos fora do upgrade() para garantir que o SQLAlchemy
# não dispare o evento before_create e tente recriá-los
# ------------------------------------------------------------------
tipo_metrica = PgEnum(
    "cpu_uso", "ram_uso", "disco_uso",
    "rede_download", "rede_upload", "processos_total",
    name="tipo_metrica_enum",
    create_type=False,
)
unidade = PgEnum(
    "percentual", "gb", "mb", "kbps", "quantidade",
    name="unidade_enum",
    create_type=False,
)
alerta_nivel = PgEnum(
    "info", "aviso", "critico",
    name="alerta_nivel_enum",
    create_type=False,
)
alerta_status = PgEnum(
    "ativo", "resolvido", "ignorado",
    name="alerta_status_enum",
    create_type=False,
)


def upgrade() -> None:

    # ------------------------------------------------------------------
    # Extensão TimescaleDB (opcional — fallback transparente para PostgreSQL padrão)
    # ------------------------------------------------------------------
    op.execute("""
        DO $$ BEGIN
            CREATE EXTENSION IF NOT EXISTS timescaledb CASCADE;
        EXCEPTION WHEN OTHERS THEN
            RAISE NOTICE 'TimescaleDB indisponível (%). Seguindo com PostgreSQL padrão.', SQLERRM;
        END $$
    """)

    # ------------------------------------------------------------------
    # ENUMs PostgreSQL
    # Ordem: criar antes das tabelas que os usam
    # ------------------------------------------------------------------
    op.execute("""
        DO $$ BEGIN
            CREATE TYPE public.tipo_metrica_enum AS ENUM (
                'cpu_uso','ram_uso','disco_uso',
                'rede_download','rede_upload','processos_total'
            );
        EXCEPTION WHEN duplicate_object THEN NULL;
        END $$
    """)

    op.execute("""
        DO $$ BEGIN
            CREATE TYPE public.unidade_enum AS ENUM (
                'percentual','gb','mb','kbps','quantidade'
            );
        EXCEPTION WHEN duplicate_object THEN NULL;
        END $$
    """)

    op.execute("""
        DO $$ BEGIN
            CREATE TYPE public.alerta_nivel_enum AS ENUM (
                'info','aviso','critico'
            );
        EXCEPTION WHEN duplicate_object THEN NULL;
        END $$
    """)

    op.execute("""
        DO $$ BEGIN
            CREATE TYPE public.alerta_status_enum AS ENUM (
                'ativo','resolvido','ignorado'
            );
        EXCEPTION WHEN duplicate_object THEN NULL;
        END $$
    """)

    # ------------------------------------------------------------------
    # Tabelas (ordem respeitando FKs)
    # ------------------------------------------------------------------

    op.create_table("usuarios",
        sa.Column("id_user",    sa.Integer(),   primary_key=True, autoincrement=True),
        sa.Column("nome",       sa.String(100), nullable=False),
        sa.Column("email",      sa.String(120), nullable=False),
        sa.Column("senha_hash", sa.String(255), nullable=False),
        sa.Column("papel",      sa.String(30),  nullable=False),
        sa.UniqueConstraint("email", name="usuarios_email_key"),
        sa.PrimaryKeyConstraint("id_user", name="usuarios_pkey"),
    )

    op.create_table("hosts",
        sa.Column("id_host",                sa.Integer(),   primary_key=True, autoincrement=True),
        sa.Column("nome",                   sa.String(100), nullable=False),
        sa.Column("ip",                     INET(),         nullable=False),
        sa.Column("sistema_operacional",    sa.String(100), nullable=False),
        sa.Column("ram_total_gb",           sa.Integer(),   nullable=False),
        sa.Column("cpu_modelo",             sa.String(100), nullable=False),
        sa.Column("cpu_nucleos",            sa.Integer(),   nullable=False),
        sa.Column("armazenamento_total_gb", sa.Integer(),   nullable=False),
        sa.Column("gpu_modelo",             sa.String(100), nullable=True),
        sa.Column("criado_em",              sa.DateTime(),  nullable=False,
                  server_default=sa.text("now()")),
        sa.Column("ativo",                  sa.Boolean(),   nullable=False,
                  server_default=sa.text("true")),
        sa.PrimaryKeyConstraint("id_host", name="hosts_pkey"),
    )

    op.create_table("monitora",
        sa.Column("id_user", sa.Integer(), nullable=False),
        sa.Column("id_host", sa.Integer(), nullable=False),
        sa.Column("data_inicio_monitoramento", sa.DateTime(), nullable=False,
                  server_default=sa.text("now()")),
        sa.ForeignKeyConstraint(["id_user"], ["usuarios.id_user"],
                                name="monitora_id_user_fkey", ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["id_host"], ["hosts.id_host"],
                                name="monitora_id_host_fkey", ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id_user", "id_host", name="monitora_pkey"),
    )

    op.create_table("metricas",
        sa.Column("id_metrica",   sa.BigInteger(), autoincrement=True),
        sa.Column("id_host",      sa.Integer(),    nullable=False),
        sa.Column("tipo_metrica", tipo_metrica,    nullable=False),
        sa.Column("valor",        sa.Double(),     nullable=False),
        sa.Column("unidade",      unidade,         nullable=False),
        sa.Column("data_coleta",  sa.DateTime(),   nullable=False),
        sa.ForeignKeyConstraint(["id_host"], ["hosts.id_host"],
                                name="metricas_id_host_fkey", ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id_metrica", "id_host", "tipo_metrica", "data_coleta",
                                name="metricas_pkey"),
    )

    op.create_table("alertas",
        sa.Column("id_alerta",     sa.Integer(),   primary_key=True, autoincrement=True),
        sa.Column("id_host",       sa.Integer(),   nullable=False),
        sa.Column("tipo_metrica",  tipo_metrica,   nullable=False),
        sa.Column("nivel",         alerta_nivel,   nullable=False),
        sa.Column("descricao",     sa.String(255), nullable=False),
        sa.Column("valor_disparo", sa.Double(),    nullable=True),
        sa.Column("criado_em",     sa.DateTime(),  nullable=False,
                  server_default=sa.text("now()")),
        sa.Column("resolvido_em",  sa.DateTime(),  nullable=True),
        sa.Column("status",        alerta_status,  nullable=False,
                  server_default=sa.text("'ativo'")),
        sa.ForeignKeyConstraint(["id_host"], ["hosts.id_host"],
                                name="alertas_id_host_fkey", ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id_alerta", name="alertas_pkey"),
    )

    op.create_table("alertas_usuarios",
        sa.Column("id_user",           sa.Integer(),  nullable=False),
        sa.Column("id_alerta",         sa.Integer(),  nullable=False),
        sa.Column("data_visualizacao", sa.DateTime(), nullable=False,
                  server_default=sa.text("now()")),
        sa.Column("status",            sa.String(20), nullable=False,
                  server_default=sa.text("'nao_lido'")),
        sa.ForeignKeyConstraint(["id_user"],  ["usuarios.id_user"],
                                name="alertas_usuarios_id_user_fkey",  ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["id_alerta"], ["alertas.id_alerta"],
                                name="alertas_usuarios_id_alerta_fkey", ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id_user", "id_alerta", name="alertas_usuarios_pkey"),
    )

    # ------------------------------------------------------------------
    # TimescaleDB — hypertable + compressão + política (opcional)
    # Em PostgreSQL padrão (ex.: Render Free), o bloco é ignorado sem erro.
    # ------------------------------------------------------------------
    op.execute("""
        DO $$ BEGIN
            PERFORM create_hypertable(
                'metricas', 'data_coleta',
                chunk_time_interval => INTERVAL '7 days',
                if_not_exists => TRUE
            );
            ALTER TABLE metricas SET (
                timescaledb.compress,
                timescaledb.compress_segmentby = 'id_host',
                timescaledb.compress_orderby   = 'data_coleta DESC'
            );
            PERFORM add_compression_policy(
                'metricas',
                INTERVAL '7 days',
                if_not_exists => TRUE
            );
        EXCEPTION WHEN OTHERS THEN
            RAISE NOTICE 'Hypertable/compressão TimescaleDB ignoradas (%). Tabela metricas padrão ativa.', SQLERRM;
        END $$
    """)

    # ------------------------------------------------------------------
    # Índices
    # ------------------------------------------------------------------
    op.execute("CREATE INDEX IF NOT EXISTS metricas_data_coleta_idx ON metricas (data_coleta DESC)")
    op.execute("CREATE INDEX IF NOT EXISTS idx_alertas_host   ON alertas (id_host)")
    op.execute("CREATE INDEX IF NOT EXISTS idx_alertas_ativos ON alertas (status) WHERE status = 'ativo'")


def downgrade() -> None:
    op.drop_table("alertas_usuarios")
    op.drop_table("alertas")
    op.drop_table("metricas")
    op.drop_table("monitora")
    op.drop_table("hosts")
    op.drop_table("usuarios")
    op.execute("DROP TYPE IF EXISTS alerta_status_enum")
    op.execute("DROP TYPE IF EXISTS alerta_nivel_enum")
    op.execute("DROP TYPE IF EXISTS unidade_enum")
    op.execute("DROP TYPE IF EXISTS tipo_metrica_enum")