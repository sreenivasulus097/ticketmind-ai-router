"""add unique constraint on pending human reviews

Revision ID: 002
Revises: 001
Create Date: 2026-09-27 10:00:00.000000

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '002'
down_revision = '001'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Create a unique index on ticket_id where status = 'pending'
    # This prevents duplicate pending reviews for the same ticket
    op.create_index(
        'idx_human_review_pending_ticket',
        'human_reviews',
        ['ticket_id'],
        unique=True,
        postgresql_where=sa.text("status = 'pending'")
    )


def downgrade() -> None:
    # Drop the unique index
    op.drop_index('idx_human_review_pending_ticket', table_name='human_reviews')
