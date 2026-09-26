import logging
from fastapi import APIRouter, Depends, Query, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from pydantic import BaseModel
from backend.db.session import get_db
from backend.db.repositories.review_repository import ReviewRepository
from backend.db.repositories.routing_repository import RoutingRepository
from backend.db.repositories.ticket_repository import TicketRepository
from backend.models.enums import ReviewStatus, TicketStatus
from uuid import UUID

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/reviews", tags=["reviews"])


class ApproveRequest(BaseModel):
    reviewer_id: str
    notes: str | None = None


class ModifyRequest(BaseModel):
    reviewer_id: str
    team: str
    urgency: str | None = None
    topic: str | None = None
    notes: str | None = None


class RejectRequest(BaseModel):
    reviewer_id: str
    notes: str | None = None


@router.get("")
async def list_reviews(
    status: str | None = None,
    page: int = Query(1, ge=1),
    per_page: int = Query(10, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
):
    """List reviews with optional status filter"""
    try:
        repo = ReviewRepository(db)
        skip = (page - 1) * per_page

        review_status = ReviewStatus.PENDING if status is None else status
        reviews, total = await repo.list_by_status(review_status, skip=skip, limit=per_page)

        return {
            "reviews": [
                {
                    "id": str(r.id),
                    "ticket_id": str(r.ticket_id),
                    "status": r.status,
                    "reason_for_review": r.reason_for_review,
                    "ml_topic": r.ml_topic,
                    "ml_urgency": r.ml_urgency,
                    "ml_confidence": r.ml_confidence,
                    "reviewer_id": r.reviewer_id,
                    "created_at": r.created_at.isoformat() if r.created_at else None,
                }
                for r in reviews
            ],
            "total": total,
            "page": page,
            "per_page": per_page,
        }
    except Exception as e:
        logger.error(f"Error listing reviews: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/{review_id}")
async def get_review(review_id: UUID, db: AsyncSession = Depends(get_db)):
    """Get detailed review with ticket and agent recommendation"""
    try:
        repo = ReviewRepository(db)
        review = await repo.get_by_id(review_id)

        if not review:
            raise HTTPException(status_code=404, detail="Review not found")

        ticket_repo = TicketRepository(db)
        ticket = await ticket_repo.get_by_id(review.ticket_id)

        return {
            "id": str(review.id),
            "ticket_id": str(review.ticket_id),
            "ticket_subject": ticket.subject if ticket else None,
            "status": review.status,
            "reason_for_review": review.reason_for_review,
            "ml_topic": review.ml_topic,
            "ml_urgency": review.ml_urgency,
            "ml_confidence": review.ml_confidence,
            "agent_recommendation": review.agent_recommendation,
            "reviewer_id": review.reviewer_id,
            "reviewer_decision": review.reviewer_decision,
            "reviewer_team": review.reviewer_team,
            "reviewer_notes": review.reviewer_notes,
            "reviewed_at": review.reviewed_at.isoformat() if review.reviewed_at else None,
            "created_at": review.created_at.isoformat() if review.created_at else None,
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error fetching review: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/{review_id}/approve")
async def approve_review(review_id: UUID, request: ApproveRequest, db: AsyncSession = Depends(get_db)):
    """Approve AI routing decision"""
    try:
        repo = ReviewRepository(db)
        review = await repo.update_status(
            review_id,
            ReviewStatus.APPROVED,
            reviewer_id=request.reviewer_id,
            reviewer_decision="approved",
            reviewer_notes=request.notes,
        )

        if not review:
            raise HTTPException(status_code=404, detail="Review not found")

        # Update ticket status
        ticket_repo = TicketRepository(db)
        await ticket_repo.update_status(review.ticket_id, TicketStatus.ROUTED)

        logger.info(f"Approved review {review_id}")
        return {"status": "approved", "review_id": str(review_id)}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error approving review: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/{review_id}/modify")
async def modify_review(review_id: UUID, request: ModifyRequest, db: AsyncSession = Depends(get_db)):
    """Override routing with custom team"""
    try:
        repo = ReviewRepository(db)
        review = await repo.update_status(
            review_id,
            ReviewStatus.MODIFIED,
            reviewer_id=request.reviewer_id,
            reviewer_decision="modified",
            reviewer_team=request.team,
            reviewer_notes=request.notes,
        )

        if not review:
            raise HTTPException(status_code=404, detail="Review not found")

        # Update routing decision if exists
        if review.routing_decision_id:
            routing_repo = RoutingRepository(db)
            decision = await routing_repo.get_by_id(review.routing_decision_id)
            if decision:
                decision.assigned_team = request.team
                if request.urgency:
                    decision.urgency_final = request.urgency
                if request.topic:
                    decision.topic_final = request.topic
                await db.commit()

        # Update ticket status
        ticket_repo = TicketRepository(db)
        await ticket_repo.update_status(review.ticket_id, TicketStatus.ROUTED)

        logger.info(f"Modified review {review_id} to team {request.team}")
        return {"status": "modified", "review_id": str(review_id), "team": request.team}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error modifying review: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/{review_id}/reject")
async def reject_review(review_id: UUID, request: RejectRequest, db: AsyncSession = Depends(get_db)):
    """Reject AI routing and escalate to manual handling"""
    try:
        repo = ReviewRepository(db)
        review = await repo.update_status(
            review_id,
            ReviewStatus.REJECTED,
            reviewer_id=request.reviewer_id,
            reviewer_decision="rejected",
            reviewer_notes=request.notes,
        )

        if not review:
            raise HTTPException(status_code=404, detail="Review not found")

        logger.info(f"Rejected review {review_id}")
        return {"status": "rejected", "review_id": str(review_id)}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error rejecting review: {e}")
        raise HTTPException(status_code=500, detail=str(e))
