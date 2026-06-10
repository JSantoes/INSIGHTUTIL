"""add_mac_address_to_hosts

Revision ID: a1b2c3d4e5f6
Revises: 2fa619fe216a
Create Date: 2026-06-03 22:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = 'a1b2c3d4e5f6'
down_revision: Union[str, None] = '2fa619fe216a'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Step 1: Add mac_address column as nullable (para hosts existentes)
    op.add_column('hosts', sa.Column('mac_address', sa.String(17), nullable=True))
    
    # Step 2: Set um valor default para hosts existentes
    op.execute("UPDATE hosts SET mac_address = 'unknown_' || id_host::text WHERE mac_address IS NULL")
    
    # Step 3: Modificar a coluna para NOT NULL
    op.alter_column('hosts', 'mac_address', nullable=False)
    
    # Step 4: Add unique constraint on mac_address
    op.create_unique_constraint('uq_hosts_mac_address', 'hosts', ['mac_address'])
    
    # Step 5: Create index for fast lookup
    op.create_index('idx_hosts_mac', 'hosts', ['mac_address'])


def downgrade() -> None:
    # Drop index
    op.drop_index('idx_hosts_mac', table_name='hosts')
    
    # Drop unique constraint
    op.drop_constraint('uq_hosts_mac_address', 'hosts', type_='unique')
    
    # Drop column
    op.drop_column('hosts', 'mac_address')
