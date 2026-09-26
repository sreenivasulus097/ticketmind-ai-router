from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from uuid import UUID
from backend.db.base import TicketPrediction


class PredictionRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def create(
        self,
        ticket_id: UUID,
        topic: str,
        topic_confidence: float,
        urgency: str,
        urgency_confidence: float,
        combined_confidence: float,
        model_version: str,
        prediction_latency_ms: int,
        raw_scores: dict,
    ) -> TicketPrediction:
        prediction = TicketPrediction(
            ticket_id=ticket_id,
            topic=topic,
            topic_confidence=topic_confidence,
            urgency=urgency,
            urgency_confidence=urgency_confidence,
            combined_confidence=combined_confidence,
            model_version=model_version,
            prediction_latency_ms=prediction_latency_ms,
            raw_scores=raw_scores,
        )
        self.db.add(prediction)
        await self.db.commit()
        await self.db.refresh(prediction)
        return prediction

    async def get_by_id(self, prediction_id: UUID) -> TicketPrediction | None:
        stmt = select(TicketPrediction).where(TicketPrediction.id == prediction_id)
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def get_latest_for_ticket(self, ticket_id: UUID) -> TicketPrediction | None:
        stmt = (
            select(TicketPrediction)
            .where(TicketPrediction.ticket_id == ticket_id)
            .order_by(TicketPrediction.created_at.desc())
            .limit(1)
        )
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()
