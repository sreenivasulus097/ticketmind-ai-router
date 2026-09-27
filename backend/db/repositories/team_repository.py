from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from db.base import Team


class TeamRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def create(self, name: str, zendesk_group_id: str, description: str = None, is_active: bool = True) -> Team:
        team = Team(
            name=name,
            zendesk_group_id=zendesk_group_id,
            description=description,
            is_active=is_active,
        )
        self.db.add(team)
        await self.db.commit()
        await self.db.refresh(team)
        return team

    async def get_by_name(self, name: str) -> Team | None:
        stmt = select(Team).where(Team.name == name)
        result = await self.db.execute(stmt)
        return result.scalars().first()

    async def get_by_group_id(self, zendesk_group_id: str) -> Team | None:
        stmt = select(Team).where(Team.zendesk_group_id == zendesk_group_id)
        result = await self.db.execute(stmt)
        return result.scalars().first()

    async def get_all_active(self) -> list[Team]:
        stmt = select(Team).where(Team.is_active == True)
        result = await self.db.execute(stmt)
        return result.scalars().all()

    async def get_all(self) -> list[Team]:
        stmt = select(Team)
        result = await self.db.execute(stmt)
        return result.scalars().all()
