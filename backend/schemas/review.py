from pydantic import BaseModel
from uuid import UUID
from datetime import datetime


class ReviewResponse(BaseModel):
    id: UUID
    ticket_id: UUID
    reason_for_review: str
    ml_topic: str
    ml_urgency: str
    ml_confidence: float
    agent_recommendation: dict | None
    status: str
    reviewer_id: str | None
    reviewer_decision: str | None
    reviewer_team: str | None
    reviewer_notes: str | None
    reviewed_at: datetime | None
    created_at: datetime

    class Config:
        from_attributes = True


class ApproveReviewRequest(BaseModel):
    reviewer_id: str
    notes: str | None = None


class ModifyReviewRequest(BaseModel):
    reviewer_id: str
    team: str
    urgency: str | None = None
    topic: str | None = None
    notes: str | None = None


class RejectReviewRequest(BaseModel):
    reviewer_id: str
    notes: str | None = None
