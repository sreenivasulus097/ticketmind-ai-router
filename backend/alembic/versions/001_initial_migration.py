"""initial migration - create all tables

Revision ID: 001
Revises:
Create Date: 2025-09-26 10:50:00.000000

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


# revision identifiers, used by Alembic.
revision = '001'
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Create tickets table
    op.create_table(
        'tickets',
        sa.Column('id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('zendesk_ticket_id', sa.String(), nullable=False),
        sa.Column('external_id', sa.String(), nullable=True),
        sa.Column('subject', sa.String(), nullable=False),
        sa.Column('description', sa.Text(), nullable=False),
        sa.Column('requester_name', sa.String(), nullable=False),
        sa.Column('requester_email', sa.String(), nullable=False),
        sa.Column('channel', sa.String(), nullable=True),
        sa.Column('raw_payload', postgresql.JSON(astext_type=sa.Text()), nullable=False),
        sa.Column('status', sa.String(), nullable=False),
        sa.Column('processing_started_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('processing_completed_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('idx_ticket_status_created', 'tickets', ['status', 'created_at'], unique=False)
    op.create_index(op.f('ix_tickets_created_at'), 'tickets', ['created_at'], unique=False)
    op.create_index(op.f('ix_tickets_status'), 'tickets', ['status'], unique=False)
    op.create_index(op.f('ix_tickets_zendesk_ticket_id'), 'tickets', ['zendesk_ticket_id'], unique=True)

    # Create model_versions table
    op.create_table(
        'model_versions',
        sa.Column('id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('version', sa.String(), nullable=False),
        sa.Column('model_type', sa.String(), nullable=False),
        sa.Column('topic_accuracy', sa.Float(), nullable=True),
        sa.Column('urgency_accuracy', sa.Float(), nullable=True),
        sa.Column('is_active', sa.Boolean(), nullable=False),
        sa.Column('model_path', sa.String(), nullable=False),
        sa.Column('trained_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('version')
    )
    op.create_index(op.f('ix_model_versions_is_active'), 'model_versions', ['is_active'], unique=False)
    op.create_index(op.f('ix_model_versions_version'), 'model_versions', ['version'], unique=True)

    # Create ticket_predictions table
    op.create_table(
        'ticket_predictions',
        sa.Column('id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('ticket_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('topic', sa.String(), nullable=False),
        sa.Column('topic_confidence', sa.Float(), nullable=False),
        sa.Column('urgency', sa.String(), nullable=False),
        sa.Column('urgency_confidence', sa.Float(), nullable=False),
        sa.Column('combined_confidence', sa.Float(), nullable=False),
        sa.Column('model_version', sa.String(), nullable=False),
        sa.Column('prediction_latency_ms', sa.Integer(), nullable=False),
        sa.Column('raw_scores', postgresql.JSON(astext_type=sa.Text()), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(['ticket_id'], ['tickets.id'], ),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_ticket_predictions_created_at'), 'ticket_predictions', ['created_at'], unique=False)
    op.create_index(op.f('ix_ticket_predictions_ticket_id'), 'ticket_predictions', ['ticket_id'], unique=False)

    # Create routing_decisions table
    op.create_table(
        'routing_decisions',
        sa.Column('id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('ticket_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('prediction_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('routing_path', sa.String(), nullable=False),
        sa.Column('assigned_team', sa.String(), nullable=False),
        sa.Column('assigned_group_id', sa.String(), nullable=False),
        sa.Column('zendesk_priority', sa.String(), nullable=False),
        sa.Column('topic_final', sa.String(), nullable=False),
        sa.Column('urgency_final', sa.String(), nullable=False),
        sa.Column('confidence_final', sa.Float(), nullable=False),
        sa.Column('reason', sa.Text(), nullable=False),
        sa.Column('rule_applied', sa.String(), nullable=True),
        sa.Column('zendesk_updated', sa.Boolean(), nullable=False),
        sa.Column('zendesk_update_error', sa.String(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(['prediction_id'], ['ticket_predictions.id'], ),
        sa.ForeignKeyConstraint(['ticket_id'], ['tickets.id'], ),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_routing_decisions_created_at'), 'routing_decisions', ['created_at'], unique=False)
    op.create_index(op.f('ix_routing_decisions_ticket_id'), 'routing_decisions', ['ticket_id'], unique=False)

    # Create agent_runs table
    op.create_table(
        'agent_runs',
        sa.Column('id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('ticket_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('routing_decision_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('agent_name', sa.String(), nullable=False),
        sa.Column('input_state', postgresql.JSON(astext_type=sa.Text()), nullable=False),
        sa.Column('output_state', postgresql.JSON(astext_type=sa.Text()), nullable=False),
        sa.Column('llm_tokens_used', sa.Integer(), nullable=True),
        sa.Column('llm_cost_usd', sa.Float(), nullable=True),
        sa.Column('duration_ms', sa.Integer(), nullable=False),
        sa.Column('error', sa.String(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(['routing_decision_id'], ['routing_decisions.id'], ),
        sa.ForeignKeyConstraint(['ticket_id'], ['tickets.id'], ),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_agent_runs_created_at'), 'agent_runs', ['created_at'], unique=False)
    op.create_index(op.f('ix_agent_runs_ticket_id'), 'agent_runs', ['ticket_id'], unique=False)

    # Create human_reviews table
    op.create_table(
        'human_reviews',
        sa.Column('id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('ticket_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('routing_decision_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('reason_for_review', sa.Text(), nullable=False),
        sa.Column('ml_topic', sa.String(), nullable=False),
        sa.Column('ml_urgency', sa.String(), nullable=False),
        sa.Column('ml_confidence', sa.Float(), nullable=False),
        sa.Column('agent_recommendation', postgresql.JSON(astext_type=sa.Text()), nullable=True),
        sa.Column('reviewer_id', sa.String(), nullable=True),
        sa.Column('reviewer_decision', sa.String(), nullable=True),
        sa.Column('reviewer_team', sa.String(), nullable=True),
        sa.Column('reviewer_notes', sa.Text(), nullable=True),
        sa.Column('status', sa.String(), nullable=False),
        sa.Column('reviewed_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(['routing_decision_id'], ['routing_decisions.id'], ),
        sa.ForeignKeyConstraint(['ticket_id'], ['tickets.id'], ),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('idx_human_review_status_created', 'human_reviews', ['status', 'created_at'], unique=False)
    op.create_index(op.f('ix_human_reviews_created_at'), 'human_reviews', ['created_at'], unique=False)
    op.create_index(op.f('ix_human_reviews_status'), 'human_reviews', ['status'], unique=False)
    op.create_index(op.f('ix_human_reviews_ticket_id'), 'human_reviews', ['ticket_id'], unique=False)

    # Create teams table
    op.create_table(
        'teams',
        sa.Column('id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('name', sa.String(), nullable=False),
        sa.Column('zendesk_group_id', sa.String(), nullable=False),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('is_active', sa.Boolean(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('name'),
        sa.UniqueConstraint('zendesk_group_id')
    )
    op.create_index(op.f('ix_teams_is_active'), 'teams', ['is_active'], unique=False)
    op.create_index(op.f('ix_teams_name'), 'teams', ['name'], unique=True)

    # Create routing_rules table
    op.create_table(
        'routing_rules',
        sa.Column('id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('name', sa.String(), nullable=False),
        sa.Column('topic', sa.String(), nullable=False),
        sa.Column('urgency', sa.String(), nullable=True),
        sa.Column('assigned_team', sa.String(), nullable=False),
        sa.Column('assigned_group_id', sa.String(), nullable=False),
        sa.Column('zendesk_priority', sa.String(), nullable=False),
        sa.Column('priority_order', sa.Integer(), nullable=False),
        sa.Column('is_active', sa.Boolean(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('name')
    )
    op.create_index(op.f('ix_routing_rules_is_active'), 'routing_rules', ['is_active'], unique=False)
    op.create_index(op.f('ix_routing_rules_name'), 'routing_rules', ['name'], unique=True)
    op.create_index(op.f('ix_routing_rules_priority_order'), 'routing_rules', ['priority_order'], unique=False)


def downgrade() -> None:
    # Drop all tables in reverse order of creation
    op.drop_table('routing_rules')
    op.drop_table('teams')
    op.drop_table('human_reviews')
    op.drop_table('agent_runs')
    op.drop_table('routing_decisions')
    op.drop_table('ticket_predictions')
    op.drop_table('model_versions')
    op.drop_table('tickets')
