from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from backend.db.session import get_db
from uuid import UUID

router = APIRouter(prefix="/reviews", tags=["reviews"])


@router.get("")
async def list_reviews(
    status: str | None = None,
    page: int = Query(1, ge=1),
    per_page: int = Query(10, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
):
    return {"reviews": [], "total": 0, "page": page, "per_page": per_page}


@router.get("/{review_id}")
async def get_review(review_id: UUID, db: AsyncSession = Depends(get_db)):
    return {"status": "placeholder"}


@router.post("/{review_id}/approve")
async def approve_review(review_id: UUID, db: AsyncSession = Depends(get_db)):
    return {"status": "placeholder"}


@router.post("/{review_id}/modify")
async def modify_review(review_id: UUID, db: AsyncSession = Depends(get_db)):
    return {"status": "placeholder"}


@router.post("/{review_id}/reject")
async def reject_review(review_id: UUID, db: AsyncSession = Depends(get_db)):
    return {"status": "placeholder"}
