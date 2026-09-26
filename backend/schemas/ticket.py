from pydantic import BaseModel, EmailStr
from uuid import UUID
from datetime import datetime
from typing import Optional


class TicketPayload(BaseModel):
    zendesk_ticket_id: str
    external_id: Optional[str] = None
    subject: str
    description: str
    requester_name: str
    requester_email: EmailStr
    channel: Optional[str] = None
    raw_payload: dict


class TicketUpdateRequest(BaseModel):
    priority: Optional[str] = None
    status: Optional[str] = None
    tags: Optional[list[str]] = None


class TicketResponse(BaseModel):
    id: UUID
    zendesk_ticket_id: str
    subject: str
    description: str
    requester_name: str
    requester_email: str
    status: str
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True
