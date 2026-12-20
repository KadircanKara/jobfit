"""location screening replaces work authorization and visa sponsorship

The user's locations are now the only location setting. The gate reports where
a remote posting requires applicants to be based, which stage 1 checks against
those locations; visa sponsorship is no longer read or stored.

`residency_checked_at` starts empty, so jobs the gate read only for work
authorization are read once more for residency.

Revision ID: e5c7b9a1d3f2
Revises: d8f2a6c1e094
Create Date: 2026-10-27 00:00:00.000000

"""
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = 'e5c7b9a1d3f2'
down_revision: str | Sequence[str] | None = 'd8f2a6c1e094'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Upgrade schema."""
    with op.batch_alter_table('jobs', schema=None) as batch_op:
        batch_op.alter_column('work_auth_required', new_column_name='residency_required')
        batch_op.add_column(sa.Column('residency_checked_at', sa.DateTime(), nullable=True))
        batch_op.drop_column('auth_checked_at')
        batch_op.drop_column('visa_sponsorship')


def downgrade() -> None:
    """Downgrade schema."""
    with op.batch_alter_table('jobs', schema=None) as batch_op:
        batch_op.add_column(sa.Column('visa_sponsorship', sa.String(length=10), nullable=True))
        batch_op.add_column(sa.Column('auth_checked_at', sa.DateTime(), nullable=True))
        batch_op.drop_column('residency_checked_at')
        batch_op.alter_column('residency_required', new_column_name='work_auth_required')
