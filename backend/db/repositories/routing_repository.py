from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from uuid import UUID
from backend.db.base import RoutingDecision


class RoutingRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def create(
        self,
        ticket_id: UUID,
        prediction_id: UUID | None,
        routing_path: str,
        assigned_team: str,
        assigned_group_id: str,
        zendesk_priority: str,
        topic_final: str,
        urgency_final: str,
        confidence_final: float,
        reason: str,
        rule_applied: str | None = None,
    ) -> RoutingDecision:
        decision = RoutingDecision(
            ticket_id=ticket_id,
            prediction_id=prediction_id,
            routing_path=routing_path,
            assigned_team=assigned_team,
            assigned_group_id=assigned_group_id,
            zendesk_priority=zendesk_priority,
            topic_final=topic_final,
            urgency_final=urgency_final,
            confidence_final=confidence_final,
            reason=reason,
            rule_applied=rule_applied,
        )
        self.db.add(decision)
        await self.db.commit()
        await self.db.refresh(decision)
        return decision

    async def get_by_id(self, decision_id: UUID) -> RoutingDecision | None:
        stmt = select(RoutingDecision).where(RoutingDecision.id == decision_id)
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def get_latest_for_ticket(self, ticket_id: UUID) -> RoutingDecision | None:
        stmt = (
            select(RoutingDecision)
            .where(RoutingDecision.ticket_id == ticket_id)
            .order_by(RoutingDecision.created_at.desc())
            .limit(1)
        )
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def update_zendesk_status(
        self,
        decision_id: UUID,
        zendesk_updated: bool,
        zendesk_update_error: str | None = None,
    ) -> RoutingDecision | None:
        decision = await self.get_by_id(decision_id)
        if decision:
            decision.zendesk_updated = zendesk_updated
            decision.zendesk_update_error = zendesk_update_error
            await self.db.commit()
            await self.db.refresh(decision)
        return decision
