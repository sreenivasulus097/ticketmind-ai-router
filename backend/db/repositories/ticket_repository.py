from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from sqlalchemy.orm import selectinload
from sqlalchemy import func
from uuid import UUID
from db.base import Ticket
from models.enums import TicketStatus


class TicketRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def create(
        self,
        zendesk_ticket_id: str,
        subject: str,
        description: str,
        requester_name: str,
        requester_email: str,
        raw_payload: dict,
        channel: str | None = None,
        external_id: str | None = None,
    ) -> Ticket:
        ticket = Ticket(
            zendesk_ticket_id=zendesk_ticket_id,
            subject=subject,
            description=description,
            requester_name=requester_name,
            requester_email=requester_email,
            channel=channel,
            external_id=external_id,
            raw_payload=raw_payload,
            status=TicketStatus.RECEIVED,
        )
        self.db.add(ticket)
        await self.db.commit()
        await self.db.refresh(ticket)
        return ticket

    async def get_by_id(self, ticket_id: UUID) -> Ticket | None:
        stmt = select(Ticket).where(Ticket.id == ticket_id).options(
            selectinload(Ticket.predictions),
            selectinload(Ticket.routing_decisions),
            selectinload(Ticket.human_reviews)
        )
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_zendesk_id(self, zendesk_ticket_id: str) -> Ticket | None:
        stmt = select(Ticket).where(Ticket.zendesk_ticket_id == zendesk_ticket_id)
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def list(
        self,
        status: str | None = None,
        skip: int = 0,
        limit: int = 10,
    ) -> tuple[list[Ticket], int]:
        query = select(Ticket).options(
            selectinload(Ticket.predictions),
            selectinload(Ticket.routing_decisions),
            selectinload(Ticket.human_reviews)
        )
        if status:
            query = query.where(Ticket.status == status)

        # Get total count
        count_stmt = select(func.count()).select_from(Ticket)
        if status:
            count_stmt = count_stmt.where(Ticket.status == status)
        count_result = await self.db.execute(count_stmt)
        total = count_result.scalar() or 0

        query = query.offset(skip).limit(limit)
        result = await self.db.execute(query)
        tickets = result.scalars().all()
        return tickets, total

    async def update_status(self, ticket_id: UUID, status: TicketStatus) -> Ticket | None:
        ticket = await self.get_by_id(ticket_id)
        if ticket:
            ticket.status = status
            await self.db.commit()
            await self.db.refresh(ticket)
        return ticket
