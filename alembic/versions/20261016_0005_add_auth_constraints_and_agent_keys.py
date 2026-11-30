from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = '0005'
down_revision: Union[str, None] = '0004'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        'usuarios',
        sa.Column('ativo', sa.Boolean(), server_default=sa.text('true'), nullable=False),
    )
    op.add_column(
        'usuarios',
        sa.Column('criado_em', sa.DateTime(), server_default=sa.text('now()'), nullable=False),
    )
    op.execute(
        "ALTER TABLE usuarios ADD CONSTRAINT ck_usuarios_papel "
        "CHECK (papel IN ('admin', 'analista', 'viewer'))"
    )

    op.create_table(
        'agent_keys',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('id_host', sa.Integer(), nullable=False),
        sa.Column('key_hash', sa.String(64), nullable=False),
        sa.Column('criado_em', sa.DateTime(), server_default=sa.text('now()'), nullable=False),
        sa.Column('revogada', sa.Boolean(), server_default=sa.text('false'), nullable=False),
        sa.ForeignKeyConstraint(['id_host'], ['hosts.id_host'], name='agent_keys_id_host_fkey', ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id', name='agent_keys_pkey'),
        sa.UniqueConstraint('key_hash', name='agent_keys_key_hash_key'),
    )
    op.create_index('idx_agent_keys_host', 'agent_keys', ['id_host'])
    op.execute("CREATE INDEX idx_agent_keys_hash ON agent_keys(key_hash) WHERE revogada = FALSE")


def downgrade() -> None:
    op.execute("DROP INDEX IF EXISTS idx_agent_keys_hash")
    op.drop_index('idx_agent_keys_host', table_name='agent_keys')
    op.drop_table('agent_keys')
    op.execute("ALTER TABLE usuarios DROP CONSTRAINT IF EXISTS ck_usuarios_papel")
    op.drop_column('usuarios', 'criado_em')
    op.drop_column('usuarios', 'ativo')

