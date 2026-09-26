from abc import ABC, abstractmethod
from typing import Optional
from backend.schemas.ticket import TicketPayload, TicketUpdateRequest


class BaseTicketingProvider(ABC):

    @abstractmethod
    async def receive_ticket(self, raw_payload: dict) -> TicketPayload:
        """Parse raw webhook payload into TicketPayload"""
        pass

    @abstractmethod
    async def get_ticket(self, ticket_id: str) -> TicketPayload:
        """Fetch full ticket details from platform"""
        pass

    @abstractmethod
    async def update_ticket(self, ticket_id: str, update: TicketUpdateRequest) -> bool:
        """Update ticket priority, status, tags"""
        pass

    @abstractmethod
    async def assign_ticket(
        self,
        ticket_id: str,
        group_id: str,
        priority: str,
        comment: Optional[str] = None
    ) -> bool:
        """Assign ticket to a group with priority"""
        pass

    @abstractmethod
    async def add_comment(
        self,
        ticket_id: str,
        body: str,
        public: bool = False
    ) -> bool:
        """Add internal note or public comment"""
        pass

    @abstractmethod
    async def validate_webhook_signature(
        self,
        raw_body: bytes,
        signature: str,
        timestamp: str
    ) -> bool:
        """Validate HMAC-SHA256 webhook signature"""
        pass
