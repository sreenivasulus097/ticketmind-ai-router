from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from sqlalchemy import func
from uuid import UUID
from db.base import HumanReview
from models.enums import ReviewStatus


class ReviewRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def create(
        self,
        ticket_id: UUID,
        reason_for_review: str,
        ml_topic: str,
        ml_urgency: str,
        ml_confidence: float,
        agent_recommendation: dict | None = None,
        routing_decision_id: UUID | None = None,
    ) -> HumanReview:
        review = HumanReview(
            ticket_id=ticket_id,
            routing_decision_id=routing_decision_id,
            reason_for_review=reason_for_review,
            ml_topic=ml_topic,
            ml_urgency=ml_urgency,
            ml_confidence=ml_confidence,
            agent_recommendation=agent_recommendation,
            status=ReviewStatus.PENDING,
        )
        self.db.add(review)
        await self.db.commit()
        await self.db.refresh(review)
        return review

    async def get_by_id(self, review_id: UUID) -> HumanReview | None:
        stmt = select(HumanReview).where(HumanReview.id == review_id)
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def get_pending_by_ticket(self, ticket_id: UUID) -> HumanReview | None:
        """Get pending review for a ticket (if exists)"""
        stmt = select(HumanReview).where(
            (HumanReview.ticket_id == ticket_id) & (HumanReview.status == ReviewStatus.PENDING)
        )
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def list_by_status(
        self,
        status: ReviewStatus,
        skip: int = 0,
        limit: int = 10,
    ) -> tuple[list[HumanReview], int]:
        query = select(HumanReview).where(HumanReview.status == status)

        # Get total count
        count_stmt = select(func.count()).select_from(HumanReview).where(HumanReview.status == status)
        count_result = await self.db.execute(count_stmt)
        total = count_result.scalar() or 0

        query = query.offset(skip).limit(limit).order_by(HumanReview.created_at.desc())
        result = await self.db.execute(query)
        reviews = result.scalars().all()
        return reviews, total

    async def update_status(
        self,
        review_id: UUID,
        status: ReviewStatus,
        reviewer_id: str | None = None,
        reviewer_decision: str | None = None,
        reviewer_team: str | None = None,
        reviewer_notes: str | None = None,
    ) -> HumanReview | None:
        review = await self.get_by_id(review_id)
        if review:
            review.status = status
            review.reviewer_id = reviewer_id
            review.reviewer_decision = reviewer_decision
            review.reviewer_team = reviewer_team
            review.reviewer_notes = reviewer_notes
            if status != ReviewStatus.PENDING:
                from datetime import datetime
                review.reviewed_at = datetime.utcnow()
            await self.db.commit()
            await self.db.refresh(review)
        return review
