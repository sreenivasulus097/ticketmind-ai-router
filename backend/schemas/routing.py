from pydantic import BaseModel
from uuid import UUID
from datetime import datetime


class RoutingDecisionResponse(BaseModel):
    id: UUID
    ticket_id: UUID
    routing_path: str
    assigned_team: str
    assigned_group_id: str
    zendesk_priority: str
    topic_final: str
    urgency_final: str
    confidence_final: float
    reason: str
    rule_applied: str | None
    zendesk_updated: bool
    created_at: datetime

    class Config:
        from_attributes = True
