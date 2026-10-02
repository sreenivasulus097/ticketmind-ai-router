"""Convert routing_rules group IDs from string to bigint type

Fixes RoutingRule.assigned_group_id to match the numeric Zendesk API requirements.

Revision ID: 004
Revises: 003
Create Date: 2026-10-02 10:00:00.000000

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy import text


# revision identifiers, used by Alembic.
revision = '004'
down_revision = '003'
branch_labels = None
depends_on = None


def upgrade() -> None:
    """Convert routing_rules.assigned_group_id from String to BigInteger"""

    # Step 1: Add temporary bigint column
    op.add_column('routing_rules', sa.Column('assigned_group_id_new', sa.BigInteger(), nullable=True))

    # Step 2: Convert and migrate data from string to bigint
    op.execute(text("""
        UPDATE routing_rules
        SET assigned_group_id_new = CAST(assigned_group_id AS BIGINT)
        WHERE assigned_group_id ~ '^[0-9]+$'
    """))

    # Step 3: Handle non-numeric values by setting to 0
    op.execute(text("""
        UPDATE routing_rules
        SET assigned_group_id_new = 0
        WHERE assigned_group_id_new IS NULL
    """))

    # Step 4: Drop old column and rename new one
    op.drop_column('routing_rules', 'assigned_group_id')
    op.alter_column('routing_rules', 'assigned_group_id_new',
                    new_column_name='assigned_group_id', nullable=False)


def downgrade() -> None:
    """Revert routing_rules group ID back to String type"""

    op.add_column('routing_rules', sa.Column('assigned_group_id_str', sa.String(), nullable=True))
    op.execute(text("""
        UPDATE routing_rules
        SET assigned_group_id_str = CAST(assigned_group_id AS VARCHAR)
    """))
    op.drop_column('routing_rules', 'assigned_group_id')
    op.alter_column('routing_rules', 'assigned_group_id_str',
                    new_column_name='assigned_group_id', nullable=False)
