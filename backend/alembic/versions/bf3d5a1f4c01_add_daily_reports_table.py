"""add daily_reports table

Revision ID: bf3d5a1f4c01
Revises: d8edd53ce7f2
Create Date: 2026-04-23 18:10:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


# revision identifiers, used by Alembic.
revision: str = 'bf3d5a1f4c01'
down_revision: Union[str, Sequence[str], None] = 'd8edd53ce7f2'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        'daily_reports',
        sa.Column('title', sa.String(length=255), nullable=False),
        sa.Column('pdf_filename', sa.String(length=255), nullable=False),
        sa.Column('pdf_path', sa.String(length=2000), nullable=False),
        sa.Column('source_group_ids', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column('query', sa.Text(), nullable=True),
        sa.Column('sync_first', sa.Boolean(), nullable=False, server_default=sa.text('true')),
        sa.Column('ignore_history', sa.Boolean(), nullable=False, server_default=sa.text('false')),
        sa.Column('documents_analyzed', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('findings_created', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('metadata', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column('id', sa.UUID(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.PrimaryKeyConstraint('id')
    )


def downgrade() -> None:
    op.drop_table('daily_reports')
