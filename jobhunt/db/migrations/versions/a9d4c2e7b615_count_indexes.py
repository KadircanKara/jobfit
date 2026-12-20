"""indexes that answer the filter and board counts without reading descriptions

A job row is mostly description text, so counting titles or countries meant
reading gigabytes to look at a few megabytes. Each index holds every column its
count needs, so SQLite answers from the index alone.

Revision ID: a9d4c2e7b615
Revises: e5c7b9a1d3f2
Create Date: 2026-12-20 00:00:00.000000

"""
from collections.abc import Sequence

from alembic import op

# revision identifiers, used by Alembic.
revision: str = 'a9d4c2e7b615'
down_revision: str | Sequence[str] | None = 'e5c7b9a1d3f2'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Upgrade schema."""
    # Created directly, not through batch_alter_table, which can rebuild the
    # whole table. `is_active` goes last so that queries for active jobs, which
    # are most of them, do not pick this index and fetch the table row by row.
    op.create_index('ix_jobs_country_title_active', 'jobs', ['country', 'title', 'is_active'])
    op.create_index('ix_jobs_board_title', 'jobs', ['board_id', 'title'])


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_index('ix_jobs_board_title', table_name='jobs')
    op.drop_index('ix_jobs_country_title_active', table_name='jobs')
