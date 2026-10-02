from sqlalchemy import Column, String, Text, DateTime, Integer, Float, Boolean, UUID, ForeignKey, JSON, Enum as SQLEnum, Index, text, BigInteger
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship
import uuid
from datetime import datetime
from models.enums import (
    TicketStatus, TicketTopic, TicketUrgency, RoutingPath, ReviewStatus, ZendeskPriority
)

Base = declarative_base()


class Ticket(Base):
    __tablename__ = "tickets"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    zendesk_ticket_id = Column(String, unique=True, index=True, nullable=False)
    external_id = Column(String, nullable=True)
    subject = Column(String, nullable=False)
    description = Column(Text, nullable=False)
    requester_name = Column(String, nullable=False)
    requester_email = Column(String, nullable=False)
    channel = Column(String, nullable=True)
    raw_payload = Column(JSON, nullable=False)
    status = Column(String, default=TicketStatus.RECEIVED.value, index=True)
    processing_started_at = Column(DateTime, nullable=True)
    processing_completed_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, index=True)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    predictions = relationship("TicketPrediction", back_populates="ticket", cascade="all, delete-orphan")
    routing_decisions = relationship("RoutingDecision", back_populates="ticket", cascade="all, delete-orphan")
    human_reviews = relationship("HumanReview", back_populates="ticket", cascade="all, delete-orphan")
    agent_runs = relationship("AgentRun", back_populates="ticket", cascade="all, delete-orphan")

    __table_args__ = (
        Index("idx_ticket_status_created", "status", "created_at"),
    )


class TicketPrediction(Base):
    __tablename__ = "ticket_predictions"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    ticket_id = Column(UUID(as_uuid=True), ForeignKey("tickets.id"), nullable=False, index=True)
    topic = Column(String, nullable=False)
    topic_confidence = Column(Float, nullable=False)
    urgency = Column(String, nullable=False)
    urgency_confidence = Column(Float, nullable=False)
    combined_confidence = Column(Float, nullable=False)
    model_version = Column(String, nullable=False)
    prediction_latency_ms = Column(Integer, nullable=False)
    raw_scores = Column(JSON, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, index=True)

    ticket = relationship("Ticket", back_populates="predictions")
    routing_decisions = relationship("RoutingDecision", back_populates="prediction")


class RoutingDecision(Base):
    __tablename__ = "routing_decisions"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    ticket_id = Column(UUID(as_uuid=True), ForeignKey("tickets.id"), nullable=False, index=True)
    prediction_id = Column(UUID(as_uuid=True), ForeignKey("ticket_predictions.id"), nullable=True)
    routing_path = Column(String, nullable=False)
    assigned_team = Column(String, nullable=False)
    assigned_group_id = Column(BigInteger, nullable=False)
    zendesk_priority = Column(String, nullable=False)
    topic_final = Column(String, nullable=False)
    urgency_final = Column(String, nullable=False)
    confidence_final = Column(Float, nullable=False)
    reason = Column(Text, nullable=False)
    rule_applied = Column(String, nullable=True)
    zendesk_updated = Column(Boolean, default=False)
    zendesk_update_error = Column(String, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, index=True)

    ticket = relationship("Ticket", back_populates="routing_decisions")
    prediction = relationship("TicketPrediction", back_populates="routing_decisions")
    agent_runs = relationship("AgentRun", back_populates="routing_decision")
    human_reviews = relationship("HumanReview", back_populates="routing_decision")


class AgentRun(Base):
    __tablename__ = "agent_runs"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    ticket_id = Column(UUID(as_uuid=True), ForeignKey("tickets.id"), nullable=False, index=True)
    routing_decision_id = Column(UUID(as_uuid=True), ForeignKey("routing_decisions.id"), nullable=True)
    agent_name = Column(String, nullable=False)
    input_state = Column(JSON, nullable=False)
    output_state = Column(JSON, nullable=False)
    llm_tokens_used = Column(Integer, nullable=True)
    llm_cost_usd = Column(Float, nullable=True)
    duration_ms = Column(Integer, nullable=False)
    error = Column(String, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, index=True)

    ticket = relationship("Ticket", back_populates="agent_runs")
    routing_decision = relationship("RoutingDecision", back_populates="agent_runs")


class HumanReview(Base):
    __tablename__ = "human_reviews"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    ticket_id = Column(UUID(as_uuid=True), ForeignKey("tickets.id"), nullable=False, index=True)
    routing_decision_id = Column(UUID(as_uuid=True), ForeignKey("routing_decisions.id"), nullable=True)
    reason_for_review = Column(Text, nullable=False)
    ml_topic = Column(String, nullable=False)
    ml_urgency = Column(String, nullable=False)
    ml_confidence = Column(Float, nullable=False)
    agent_recommendation = Column(JSON, nullable=True)
    reviewer_id = Column(String, nullable=True)
    reviewer_decision = Column(String, nullable=True)
    reviewer_team = Column(String, nullable=True)
    reviewer_notes = Column(Text, nullable=True)
    status = Column(String, default=ReviewStatus.PENDING.value, index=True)
    reviewed_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, index=True)

    ticket = relationship("Ticket", back_populates="human_reviews")
    routing_decision = relationship("RoutingDecision", back_populates="human_reviews")

    __table_args__ = (
        Index("idx_human_review_status_created", "status", "created_at"),
        Index("idx_human_review_pending_ticket", "ticket_id", unique=True,
              postgresql_where=text("status = 'pending'")),
    )


class Team(Base):
    __tablename__ = "teams"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String, unique=True, nullable=False, index=True)
    zendesk_group_id = Column(BigInteger, nullable=False, unique=True)
    description = Column(Text, nullable=True)
    is_active = Column(Boolean, default=True, index=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class RoutingRule(Base):
    __tablename__ = "routing_rules"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String, unique=True, nullable=False, index=True)
    topic = Column(String, nullable=False)
    urgency = Column(String, nullable=True)
    assigned_team = Column(String, nullable=False)
    assigned_group_id = Column(BigInteger, nullable=False)
    zendesk_priority = Column(String, nullable=False)
    priority_order = Column(Integer, nullable=False, index=True)
    is_active = Column(Boolean, default=True, index=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class ModelVersion(Base):
    __tablename__ = "model_versions"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    version = Column(String, unique=True, nullable=False, index=True)
    model_type = Column(String, nullable=False)
    topic_accuracy = Column(Float, nullable=True)
    urgency_accuracy = Column(Float, nullable=True)
    is_active = Column(Boolean, default=True, index=True)
    model_path = Column(String, nullable=False)
    trained_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
