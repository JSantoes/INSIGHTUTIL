"""add_setor_cidr_and_dominios_bloqueados

Revision ID: 0006
Revises: 0005
Create Date: 2026-12-01
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "0006"
down_revision: Union[str, None] = "0005"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("setores", sa.Column("cidr_block", sa.String(43), nullable=True))
    op.add_column("setores", sa.Column("capacidade_hosts", sa.Integer(), nullable=True))

    op.create_table(
        "dominios_bloqueados",
        sa.Column("id_dominio", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("dominio", sa.String(255), nullable=False),
        sa.Column("motivo", sa.String(255), nullable=True),
        sa.Column("id_setor", sa.Integer(), nullable=True),
        sa.Column("ativo", sa.Boolean(), server_default=sa.text("true"), nullable=False),
        sa.Column("criado_em", sa.DateTime(), server_default=sa.text("now()"), nullable=False),
        sa.Column("criado_por", sa.Integer(), nullable=True),
        sa.ForeignKeyConstraint(
            ["id_setor"],
            ["setores.id_setor"],
            name="dominios_bloqueados_id_setor_fkey",
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["criado_por"],
            ["usuarios.id_user"],
            name="dominios_bloqueados_criado_por_fkey",
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id_dominio", name="dominios_bloqueados_pkey"),
        sa.UniqueConstraint("dominio", name="uq_dominios_bloqueados_dominio"),
    )
    op.create_index("idx_dominios_bloqueados_ativo", "dominios_bloqueados", ["ativo"])
    op.create_index("idx_dominios_bloqueados_setor", "dominios_bloqueados", ["id_setor"])


def downgrade() -> None:
    op.drop_index("idx_dominios_bloqueados_setor", table_name="dominios_bloqueados")
    op.drop_index("idx_dominios_bloqueados_ativo", table_name="dominios_bloqueados")
    op.drop_table("dominios_bloqueados")
    op.drop_column("setores", "capacidade_hosts")
    op.drop_column("setores", "cidr_block")
