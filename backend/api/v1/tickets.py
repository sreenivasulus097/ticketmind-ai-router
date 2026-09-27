import logging
from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlalchemy.ext.asyncio import AsyncSession
from datetime import datetime
from db.session import get_db
from db.repositories.ticket_repository import TicketRepository
from db.repositories.prediction_repository import PredictionRepository
from db.repositories.routing_repository import RoutingRepository
from db.repositories.review_repository import ReviewRepository
from services.ticket_service import TicketService
from providers.ticketing.mock import MockTicketingProvider
from providers.queue.base import BaseQueueProvider
from app.dependencies import get_queue_provider
from config.settings import settings
from worker.processor import TicketProcessor
from schemas.ticket import TicketResponse
from uuid import UUID

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/tickets", tags=["tickets"])


@router.post("/webhook")
async def webhook_receive(
    request: Request,
    db: AsyncSession = Depends(get_db),
    queue_provider: BaseQueueProvider = Depends(get_queue_provider)
):
    """Receive ticket from Zendesk webhook and queue for processing"""
    try:
        raw_payload = await request.json()
        logger.info(f"Webhook received with payload: {raw_payload.get('id', 'unknown')}")

        provider = MockTicketingProvider()
        service = TicketService(db, provider)

        ticket = await service.ingest_ticket(raw_payload)
        logger.info(f"Ticket ingested: {ticket.id}, zendesk_id: {ticket.zendesk_ticket_id}")

        # Prepare message for queue
        queue_message = {
            "ticket_id": str(ticket.id),
            "zendesk_ticket_id": ticket.zendesk_ticket_id,
            "subject": ticket.subject,
            "description": ticket.description,
            "requester_name": ticket.requester_name,
            "requester_email": ticket.requester_email,
            "status": ticket.status,
            "channel": ticket.channel,
            "received_at": datetime.utcnow().isoformat()
        }

        # Send to queue
        queue_name = settings.azure_service_bus_queue_name
        logger.info(f"Pushing ticket to queue '{queue_name}': {ticket.zendesk_ticket_id}")

        queue_sent = await queue_provider.send_message(queue_name, queue_message)

        if queue_sent:
            logger.info(f"Message successfully sent to queue for ticket: {ticket.zendesk_ticket_id}")
        else:
            logger.warning(f"Failed to send message to queue for ticket: {ticket.zendesk_ticket_id}")

        return {
            "status": "received",
            "ticket_id": str(ticket.id),
            "zendesk_ticket_id": ticket.zendesk_ticket_id,
            "queued": queue_sent
        }
    except Exception as e:
        logger.error(f"Error receiving webhook: {e}", exc_info=True)
        raise HTTPException(status_code=400, detail=str(e))


@router.post("")
async def submit_ticket(
    subject: str,
    description: str,
    requester_name: str,
    requester_email: str,
    channel: str | None = None,
    db: AsyncSession = Depends(get_db),
):
    """Manually submit a ticket"""
    try:
        provider = MockTicketingProvider()
        service = TicketService(db, provider)

        raw_payload = {
            "id": f"MANUAL-{int(__import__('time').time())}",
            "subject": subject,
            "description": description,
            "requester_name": requester_name,
            "requester_email": requester_email,
            "channel": channel or "api",
        }

        ticket = await service.ingest_ticket(raw_payload)

        return {
            "status": "submitted",
            "ticket_id": str(ticket.id),
            "zendesk_ticket_id": ticket.zendesk_ticket_id,
        }
    except Exception as e:
        logger.error(f"Error submitting ticket: {e}")
        raise HTTPException(status_code=400, detail=str(e))


@router.get("")
async def list_tickets(
    page: int = Query(1, ge=1),
    per_page: int = Query(10, ge=1, le=100),
    status: str | None = None,
    topic: str | None = None,
    urgency: str | None = None,
    db: AsyncSession = Depends(get_db),
):
    """List all tickets with pagination and filters"""
    try:
        repo = TicketRepository(db)
        skip = (page - 1) * per_page
        tickets, total = await repo.list(status=status, skip=skip, limit=per_page)

        return {
            "tickets": [
                {
                    "id": str(t.id),
                    "zendesk_ticket_id": t.zendesk_ticket_id,
                    "subject": t.subject,
                    "status": t.status,
                    "requester_email": t.requester_email,
                    "created_at": t.created_at.isoformat() if t.created_at else None,
                    "topic": t.predictions[0].topic if t.predictions else None,
                    "urgency": t.predictions[0].urgency if t.predictions else None,
                    "ml_confidence": t.predictions[0].combined_confidence if t.predictions else None,
                }
                for t in tickets
            ],
            "total": total,
            "page": page,
            "per_page": per_page,
            "pages": (total + per_page - 1) // per_page,
        }
    except Exception as e:
        logger.error(f"Error listing tickets: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/{ticket_id}")
async def get_ticket(ticket_id: UUID, db: AsyncSession = Depends(get_db)):
    """Get full ticket details with all related data"""
    try:
        repo = TicketRepository(db)
        ticket = await repo.get_by_id(ticket_id)

        if not ticket:
            raise HTTPException(status_code=404, detail="Ticket not found")

        prediction = ticket.predictions[0] if ticket.predictions else None
        routing = ticket.routing_decisions[0] if ticket.routing_decisions else None
        review = ticket.human_reviews[0] if ticket.human_reviews else None

        return {
            "ticket": {
                "id": str(ticket.id),
                "zendesk_ticket_id": ticket.zendesk_ticket_id,
                "subject": ticket.subject,
                "description": ticket.description,
                "requester_name": ticket.requester_name,
                "requester_email": ticket.requester_email,
                "status": ticket.status,
                "created_at": ticket.created_at.isoformat() if ticket.created_at else None,
            },
            "prediction": {
                "topic": prediction.topic,
                "topic_confidence": prediction.topic_confidence,
                "urgency": prediction.urgency,
                "urgency_confidence": prediction.urgency_confidence,
                "combined_confidence": prediction.combined_confidence,
                "model_version": prediction.model_version,
            } if prediction else None,
            "routing_decision": {
                "assigned_team": routing.assigned_team,
                "zendesk_priority": routing.zendesk_priority,
                "topic_final": routing.topic_final,
                "urgency_final": routing.urgency_final,
                "confidence_final": routing.confidence_final,
                "reason": routing.reason,
            } if routing else None,
            "human_review": {
                "id": str(review.id),
                "status": review.status,
                "reason_for_review": review.reason_for_review,
            } if review else None,
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error fetching ticket: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/{ticket_id}/decision")
async def get_ticket_decision(ticket_id: UUID, db: AsyncSession = Depends(get_db)):
    """Get routing decision for a ticket"""
    try:
        routing_repo = RoutingRepository(db)
        decision = await routing_repo.get_latest_for_ticket(ticket_id)

        if not decision:
            raise HTTPException(status_code=404, detail="No routing decision found")

        return {
            "id": str(decision.id),
            "assigned_team": decision.assigned_team,
            "assigned_group_id": decision.assigned_group_id,
            "zendesk_priority": decision.zendesk_priority,
            "topic_final": decision.topic_final,
            "urgency_final": decision.urgency_final,
            "confidence_final": decision.confidence_final,
            "routing_path": decision.routing_path,
            "reason": decision.reason,
            "zendesk_updated": decision.zendesk_updated,
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error fetching decision: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/{ticket_id}/process")
async def process_ticket(ticket_id: UUID, db: AsyncSession = Depends(get_db)):
    """Manually trigger processing for a ticket"""
    try:
        repo = TicketRepository(db)
        ticket = await repo.get_by_id(ticket_id)

        if not ticket:
            raise HTTPException(status_code=404, detail="Ticket not found")

        processor = TicketProcessor()
        success = await processor.process_ticket(db, ticket.zendesk_ticket_id)

        if not success:
            raise HTTPException(status_code=500, detail="Processing failed")

        return {"status": "processing_complete", "ticket_id": str(ticket_id)}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error processing ticket: {e}")
        raise HTTPException(status_code=500, detail=str(e))
