from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = '0004'
down_revision: Union[str, None] = 'a1b2c3d4e5f6'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        'setores',
        sa.Column('id_setor', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('nome', sa.String(100), nullable=False),
        sa.Column('descricao', sa.String(255), nullable=True),
        sa.Column('ativo', sa.Boolean(), server_default=sa.text('true'), nullable=False),
        sa.Column('criado_em', sa.DateTime(), server_default=sa.text('now()'), nullable=False),
        sa.PrimaryKeyConstraint('id_setor', name='setores_pkey'),
        sa.UniqueConstraint('nome', name='uq_setores_nome'),
    )
    op.add_column('hosts', sa.Column('id_setor', sa.Integer(), nullable=True))
    op.create_foreign_key(
        'hosts_id_setor_fkey', 'hosts', 'setores',
        ['id_setor'], ['id_setor'], ondelete='SET NULL',
    )
    op.create_index('idx_hosts_setor', 'hosts', ['id_setor'])
    op.execute(
        "CREATE INDEX IF NOT EXISTS idx_metricas_host_tempo "
        "ON metricas (id_host, data_coleta DESC)"
    )


def downgrade() -> None:
    op.execute("DROP INDEX IF EXISTS idx_metricas_host_tempo")
    op.drop_index('idx_hosts_setor', table_name='hosts')
    op.drop_constraint('hosts_id_setor_fkey', 'hosts', type_='foreignkey')
    op.drop_column('hosts', 'id_setor')
    op.drop_table('setores')

