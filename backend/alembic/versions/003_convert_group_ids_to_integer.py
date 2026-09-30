"""Convert group IDs from string to integer type

This migration fixes the group ID type to be numeric as required by Zendesk API.
Zendesk requires numeric group IDs, not string identifiers.

Revision ID: 003
Revises: 002
Create Date: 2026-09-30 10:00:00.000000

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy import text


# revision identifiers, used by Alembic.
revision = '003'
down_revision = '002'
branch_labels = None
depends_on = None


def upgrade() -> None:
    """Convert group IDs from String to BigInteger (64-bit)"""

    # For routing_decisions table: add new bigint column, migrate data, drop old column
    # Step 1: Add temporary bigint column
    op.add_column('routing_decisions', sa.Column('assigned_group_id_new', sa.BigInteger(), nullable=True))

    # Step 2: Convert and migrate data from string to bigint
    op.execute(text("""
        UPDATE routing_decisions
        SET assigned_group_id_new = CAST(assigned_group_id AS BIGINT)
        WHERE assigned_group_id ~ '^[0-9]+$'
    """))

    # Step 3: Handle non-numeric values by setting to 0
    op.execute(text("""
        UPDATE routing_decisions
        SET assigned_group_id_new = 0
        WHERE assigned_group_id_new IS NULL
    """))

    # Step 4: Drop old column and rename new one
    op.drop_column('routing_decisions', 'assigned_group_id')
    op.alter_column('routing_decisions', 'assigned_group_id_new',
                    new_column_name='assigned_group_id', nullable=False)

    # For teams table: add new bigint column, migrate data, drop old column
    # Step 1: Add temporary bigint column
    op.add_column('teams', sa.Column('zendesk_group_id_new', sa.BigInteger(), nullable=True))

    # Step 2: Convert and migrate data from string to bigint
    op.execute(text("""
        UPDATE teams
        SET zendesk_group_id_new = CAST(zendesk_group_id AS BIGINT)
        WHERE zendesk_group_id ~ '^[0-9]+$'
    """))

    # Step 3: Handle non-numeric values by setting to 0
    op.execute(text("""
        UPDATE teams
        SET zendesk_group_id_new = 0
        WHERE zendesk_group_id_new IS NULL
    """))

    # Step 4: Drop old column and rename new one
    op.drop_column('teams', 'zendesk_group_id')
    op.alter_column('teams', 'zendesk_group_id_new',
                    new_column_name='zendesk_group_id', nullable=False)


def downgrade() -> None:
    """Revert group IDs back to String type"""

    # For routing_decisions table: convert back to string
    op.add_column('routing_decisions', sa.Column('assigned_group_id_str', sa.String(), nullable=True))
    op.execute(text("""
        UPDATE routing_decisions
        SET assigned_group_id_str = CAST(assigned_group_id AS VARCHAR)
    """))
    op.drop_column('routing_decisions', 'assigned_group_id')
    op.alter_column('routing_decisions', 'assigned_group_id_str',
                    new_column_name='assigned_group_id', nullable=False)

    # For teams table: convert back to string
    op.add_column('teams', sa.Column('zendesk_group_id_str', sa.String(), nullable=True))
    op.execute(text("""
        UPDATE teams
        SET zendesk_group_id_str = CAST(zendesk_group_id AS VARCHAR)
    """))
    op.drop_column('teams', 'zendesk_group_id')
    op.alter_column('teams', 'zendesk_group_id_str',
                    new_column_name='zendesk_group_id', nullable=False)
