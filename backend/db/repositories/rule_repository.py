from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from uuid import UUID
from backend.db.base import RoutingRule


class RuleRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def create(
        self,
        name: str,
        topic: str,
        assigned_team: str,
        assigned_group_id: str,
        zendesk_priority: str,
        priority_order: int,
        urgency: str | None = None,
        is_active: bool = True,
    ) -> RoutingRule:
        rule = RoutingRule(
            name=name,
            topic=topic,
            urgency=urgency,
            assigned_team=assigned_team,
            assigned_group_id=assigned_group_id,
            zendesk_priority=zendesk_priority,
            priority_order=priority_order,
            is_active=is_active,
        )
        self.db.add(rule)
        await self.db.commit()
        await self.db.refresh(rule)
        return rule

    async def get_all_active(self) -> list[RoutingRule]:
        stmt = select(RoutingRule).where(RoutingRule.is_active == True).order_by(RoutingRule.priority_order)
        result = await self.db.execute(stmt)
        return result.scalars().all()

    async def get_by_id(self, rule_id: UUID) -> RoutingRule | None:
        stmt = select(RoutingRule).where(RoutingRule.id == rule_id)
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_name(self, name: str) -> RoutingRule | None:
        stmt = select(RoutingRule).where(RoutingRule.name == name)
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()
