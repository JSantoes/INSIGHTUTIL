"""add organizacoes multi-tenant, oraculo role, audit logs and lgpd fields

Revision ID: 0007
Revises: 0006
Create Date: 2026-12-02 17:00:00.000000
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "0007"
down_revision: Union[str, None] = "0006"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 1. Tabela organizacoes (multi-tenant / instâncias conectadas)
    op.create_table(
        "organizacoes",
        sa.Column("id_org", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("nome", sa.String(length=120), nullable=False),
        sa.Column("slug", sa.String(length=120), nullable=False),
        sa.Column("enrollment_key_hash", sa.String(length=64), nullable=True),
        sa.Column("enrollment_key_prefix", sa.String(length=16), nullable=True),
        sa.Column("versao_app", sa.String(length=30), server_default=sa.text("'1.0.0'"), nullable=True),
        sa.Column("origem_instalacao", sa.String(length=60), server_default=sa.text("'web'"), nullable=True),
        sa.Column("ativo", sa.Boolean(), server_default=sa.text("true"), nullable=False),
        sa.Column("criado_em", sa.DateTime(), server_default=sa.text("now()"), nullable=False),
        sa.Column("ultima_atividade", sa.DateTime(), nullable=True),
        sa.PrimaryKeyConstraint("id_org"),
        sa.UniqueConstraint("slug", name="uq_organizacoes_slug"),
        sa.UniqueConstraint("enrollment_key_hash", name="uq_organizacoes_enrollment_key_hash"),
    )
    op.create_index("ix_organizacoes_enrollment_key_hash", "organizacoes", ["enrollment_key_hash"], unique=True)

    # 2. Tabela logs_auditoria (OWASP A09 + LGPD Art. 37)
    op.create_table(
        "logs_auditoria",
        sa.Column("id_log", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("id_org", sa.Integer(), nullable=True),
        sa.Column("id_user", sa.Integer(), nullable=True),
        sa.Column("acao", sa.String(length=80), nullable=False),
        sa.Column("recurso", sa.String(length=120), nullable=True),
        sa.Column("detalhes", sa.String(length=500), nullable=True),
        sa.Column("ip_origem", sa.String(length=64), nullable=True),
        sa.Column("criado_em", sa.DateTime(), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["id_org"], ["organizacoes.id_org"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["id_user"], ["usuarios.id_user"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id_log"),
    )
    op.create_index("ix_logs_auditoria_id_org", "logs_auditoria", ["id_org"])
    op.create_index("ix_logs_auditoria_id_user", "logs_auditoria", ["id_user"])
    op.create_index("ix_logs_auditoria_acao", "logs_auditoria", ["acao"])
    op.create_index("ix_logs_auditoria_criado_em", "logs_auditoria", ["criado_em"])

    # 3. Colunas multi-tenant e LGPD em usuarios
    op.add_column("usuarios", sa.Column("id_org", sa.Integer(), nullable=True))
    op.add_column("usuarios", sa.Column("consentimento_lgpd", sa.Boolean(), server_default=sa.text("false"), nullable=False))
    op.add_column("usuarios", sa.Column("consentimento_lgpd_em", sa.DateTime(), nullable=True))
    op.add_column("usuarios", sa.Column("versao_termos", sa.String(length=20), nullable=True))
    op.add_column("usuarios", sa.Column("anonimizado_em", sa.DateTime(), nullable=True))
    op.create_foreign_key("fk_usuarios_id_org", "usuarios", "organizacoes", ["id_org"], ["id_org"], ondelete="SET NULL")
    op.create_index("ix_usuarios_id_org", "usuarios", ["id_org"])

    # 4. Colunas multi-tenant em setores, hosts e dominios_bloqueados
    op.add_column("setores", sa.Column("id_org", sa.Integer(), nullable=True))
    op.create_foreign_key("fk_setores_id_org", "setores", "organizacoes", ["id_org"], ["id_org"], ondelete="SET NULL")
    op.create_index("ix_setores_id_org", "setores", ["id_org"])

    op.add_column("hosts", sa.Column("id_org", sa.Integer(), nullable=True))
    op.add_column("hosts", sa.Column("owner_user_id", sa.Integer(), nullable=True))
    op.create_foreign_key("fk_hosts_id_org", "hosts", "organizacoes", ["id_org"], ["id_org"], ondelete="SET NULL")
    op.create_foreign_key("fk_hosts_owner_user_id", "hosts", "usuarios", ["owner_user_id"], ["id_user"], ondelete="SET NULL")
    op.create_index("ix_hosts_id_org", "hosts", ["id_org"])

    op.add_column("dominios_bloqueados", sa.Column("id_org", sa.Integer(), nullable=True))
    op.create_foreign_key("fk_dominios_id_org", "dominios_bloqueados", "organizacoes", ["id_org"], ["id_org"], ondelete="SET NULL")
    op.create_index("ix_dominios_bloqueados_id_org", "dominios_bloqueados", ["id_org"])

    # 5. Ajusta unicidade de setores.nome e dominios_bloqueados.dominio para escopo por organização
    op.execute(
        """
        DO $$
        BEGIN
            IF EXISTS (SELECT 1 FROM pg_constraint WHERE conname = 'setores_nome_key') THEN
                ALTER TABLE setores DROP CONSTRAINT setores_nome_key;
            END IF;
            IF EXISTS (SELECT 1 FROM pg_constraint WHERE conname = 'uq_dominios_bloqueados_dominio') THEN
                ALTER TABLE dominios_bloqueados DROP CONSTRAINT uq_dominios_bloqueados_dominio;
            END IF;
            IF EXISTS (SELECT 1 FROM pg_constraint WHERE conname = 'dominios_bloqueados_dominio_key') THEN
                ALTER TABLE dominios_bloqueados DROP CONSTRAINT dominios_bloqueados_dominio_key;
            END IF;
        END $$;
        """
    )
    op.execute(
        "CREATE UNIQUE INDEX IF NOT EXISTS uq_setores_org_nome ON setores (COALESCE(id_org, 0), lower(nome))"
    )
    op.execute(
        "CREATE UNIQUE INDEX IF NOT EXISTS uq_dominios_org_dominio ON dominios_bloqueados (COALESCE(id_org, 0), lower(dominio))"
    )

    # 5b. Atualiza check constraint ck_usuarios_papel para permitir o perfil 'oraculo'
    op.execute(
        """
        DO $$
        BEGIN
            IF EXISTS (SELECT 1 FROM pg_constraint WHERE conname = 'ck_usuarios_papel') THEN
                ALTER TABLE usuarios DROP CONSTRAINT ck_usuarios_papel;
            END IF;
        END $$;
        ALTER TABLE usuarios
        ADD CONSTRAINT ck_usuarios_papel CHECK (papel IN ('oraculo', 'admin', 'analista', 'operador'));
        """
    )

    # 6. Backfill: cria organização padrão, vincula dados existentes e promove primeiro admin a oraculo
    op.execute(
        """
        INSERT INTO organizacoes (nome, slug, origem_instalacao, ativo, ultima_atividade)
        VALUES ('Instância Principal', 'instancia-principal', 'render', true, now())
        ON CONFLICT (slug) DO NOTHING;

        UPDATE usuarios
        SET id_org = (SELECT id_org FROM organizacoes WHERE slug = 'instancia-principal' LIMIT 1)
        WHERE id_org IS NULL;

        UPDATE setores
        SET id_org = (SELECT id_org FROM organizacoes WHERE slug = 'instancia-principal' LIMIT 1)
        WHERE id_org IS NULL;

        UPDATE hosts
        SET id_org = (SELECT id_org FROM organizacoes WHERE slug = 'instancia-principal' LIMIT 1)
        WHERE id_org IS NULL;

        UPDATE dominios_bloqueados
        SET id_org = (SELECT id_org FROM organizacoes WHERE slug = 'instancia-principal' LIMIT 1)
        WHERE id_org IS NULL;

        UPDATE usuarios
        SET papel = 'oraculo',
            consentimento_lgpd = true,
            consentimento_lgpd_em = COALESCE(consentimento_lgpd_em, now()),
            versao_termos = COALESCE(versao_termos, '1.0')
        WHERE id_user = (
            SELECT MIN(id_user) FROM usuarios WHERE papel IN ('admin', 'oraculo') AND ativo = true
        );
        """
    )


def downgrade() -> None:
    op.execute("UPDATE usuarios SET papel = 'admin' WHERE papel = 'oraculo'")
    op.execute(
        """
        DO $$
        BEGIN
            IF EXISTS (SELECT 1 FROM pg_constraint WHERE conname = 'ck_usuarios_papel') THEN
                ALTER TABLE usuarios DROP CONSTRAINT ck_usuarios_papel;
            END IF;
        END $$;
        ALTER TABLE usuarios
        ADD CONSTRAINT ck_usuarios_papel CHECK (papel IN ('admin', 'analista', 'operador'));
        """
    )
    op.execute("DROP INDEX IF EXISTS uq_dominios_org_dominio")
    op.execute("DROP INDEX IF EXISTS uq_setores_org_nome")

    op.drop_index("ix_dominios_bloqueados_id_org", table_name="dominios_bloqueados")
    op.drop_constraint("fk_dominios_id_org", "dominios_bloqueados", type_="foreignkey")
    op.drop_column("dominios_bloqueados", "id_org")

    op.drop_index("ix_hosts_id_org", table_name="hosts")
    op.drop_constraint("fk_hosts_owner_user_id", "hosts", type_="foreignkey")
    op.drop_constraint("fk_hosts_id_org", "hosts", type_="foreignkey")
    op.drop_column("hosts", "owner_user_id")
    op.drop_column("hosts", "id_org")

    op.drop_index("ix_setores_id_org", table_name="setores")
    op.drop_constraint("fk_setores_id_org", "setores", type_="foreignkey")
    op.drop_column("setores", "id_org")

    op.drop_index("ix_usuarios_id_org", table_name="usuarios")
    op.drop_constraint("fk_usuarios_id_org", "usuarios", type_="foreignkey")
    op.drop_column("usuarios", "anonimizado_em")
    op.drop_column("usuarios", "versao_termos")
    op.drop_column("usuarios", "consentimento_lgpd_em")
    op.drop_column("usuarios", "consentimento_lgpd")
    op.drop_column("usuarios", "id_org")

    op.drop_index("ix_logs_auditoria_criado_em", table_name="logs_auditoria")
    op.drop_index("ix_logs_auditoria_acao", table_name="logs_auditoria")
    op.drop_index("ix_logs_auditoria_id_user", table_name="logs_auditoria")
    op.drop_index("ix_logs_auditoria_id_org", table_name="logs_auditoria")
    op.drop_table("logs_auditoria")

    op.drop_index("ix_organizacoes_enrollment_key_hash", table_name="organizacoes")
    op.drop_table("organizacoes")
