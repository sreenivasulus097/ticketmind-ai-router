from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from backend.db.session import get_db
from uuid import UUID

router = APIRouter(prefix="/tickets", tags=["tickets"])


@router.post("/webhook")
async def webhook_receive(db: AsyncSession = Depends(get_db)):
    return {"status": "placeholder"}


@router.post("")
async def submit_ticket(db: AsyncSession = Depends(get_db)):
    return {"status": "placeholder"}


@router.get("")
async def list_tickets(
    page: int = Query(1, ge=1),
    per_page: int = Query(10, ge=1, le=100),
    status: str | None = None,
    topic: str | None = None,
    urgency: str | None = None,
    db: AsyncSession = Depends(get_db),
):
    return {"tickets": [], "total": 0, "page": page, "per_page": per_page}


@router.get("/{ticket_id}")
async def get_ticket(ticket_id: UUID, db: AsyncSession = Depends(get_db)):
    return {"status": "placeholder"}


@router.get("/{ticket_id}/decision")
async def get_ticket_decision(ticket_id: UUID, db: AsyncSession = Depends(get_db)):
    return {"status": "placeholder"}


@router.post("/{ticket_id}/process")
async def process_ticket(ticket_id: UUID, db: AsyncSession = Depends(get_db)):
    return {"status": "placeholder"}
