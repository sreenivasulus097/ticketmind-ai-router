import logging
from sqlalchemy.ext.asyncio import AsyncSession
from uuid import UUID
from backend.db.base import Ticket, TicketPrediction, RoutingDecision, HumanReview
from backend.db.repositories.ticket_repository import TicketRepository
from backend.models.enums import TicketStatus
from backend.schemas.ticket import TicketPayload
from backend.providers.ticketing.base import BaseTicketingProvider

logger = logging.getLogger(__name__)


class TicketService:
    def __init__(self, db: AsyncSession, ticketing_provider: BaseTicketingProvider):
        self.db = db
        self.repository = TicketRepository(db)
        self.ticketing_provider = ticketing_provider

    async def ingest_ticket(self, raw_payload: dict) -> Ticket:
        """Ingest ticket from webhook, check for duplicates"""
        ticket_payload = await self.ticketing_provider.receive_ticket(raw_payload)

        # Check if ticket already exists
        existing = await self.repository.get_by_zendesk_id(ticket_payload.zendesk_ticket_id)
        if existing:
            logger.info(f"Ticket {ticket_payload.zendesk_ticket_id} already exists, skipping")
            return existing

        # Create new ticket
        ticket = await self.repository.create(
            zendesk_ticket_id=ticket_payload.zendesk_ticket_id,
            subject=ticket_payload.subject,
            description=ticket_payload.description,
            requester_name=ticket_payload.requester_name,
            requester_email=ticket_payload.requester_email,
            channel=ticket_payload.channel,
            external_id=ticket_payload.external_id,
            raw_payload=ticket_payload.raw_payload,
        )

        logger.info(f"Ingested ticket {ticket.id}: {ticket_payload.zendesk_ticket_id}")
        return ticket

    async def get_ticket_full(self, ticket_id: UUID) -> dict:
        """Get ticket with all related data"""
        ticket = await self.repository.get_by_id(ticket_id)
        if not ticket:
            return None

        return {
            "ticket": ticket,
            "prediction": ticket.predictions[0] if ticket.predictions else None,
            "routing_decision": ticket.routing_decisions[0] if ticket.routing_decisions else None,
            "human_review": ticket.human_reviews[0] if ticket.human_reviews else None,
            "agent_runs": ticket.agent_runs,
        }

    async def update_ticket_status(self, ticket_id: UUID, status: TicketStatus) -> Ticket | None:
        """Update ticket status"""
        return await self.repository.update_status(ticket_id, status)

    async def list_tickets(
        self,
        status: str | None = None,
        topic: str | None = None,
        urgency: str | None = None,
        skip: int = 0,
        limit: int = 10,
    ) -> tuple[list[Ticket], int]:
        """List tickets with optional filters"""
        # Basic filtering on status, more filters would require repository expansion
        return await self.repository.list(status=status, skip=skip, limit=limit)
