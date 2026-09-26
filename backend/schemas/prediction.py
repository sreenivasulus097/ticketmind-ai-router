from pydantic import BaseModel
from uuid import UUID
from datetime import datetime


class PredictionResponse(BaseModel):
    id: UUID
    ticket_id: UUID
    topic: str
    topic_confidence: float
    urgency: str
    urgency_confidence: float
    combined_confidence: float
    model_version: str
    prediction_latency_ms: int
    raw_scores: dict
    created_at: datetime

    class Config:
        from_attributes = True
