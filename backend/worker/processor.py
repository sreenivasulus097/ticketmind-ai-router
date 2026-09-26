import asyncio
import logging
from sqlalchemy.ext.asyncio import AsyncSession
from datetime import datetime
from uuid import uuid4

from backend.db.session import AsyncSessionLocal
from backend.db.base import Ticket, AgentRun
from backend.db.repositories.ticket_repository import TicketRepository
from backend.db.repositories.prediction_repository import PredictionRepository
from backend.db.repositories.routing_repository import RoutingRepository
from backend.db.repositories.review_repository import ReviewRepository
from backend.ml.mock_classifier import MockMLClassifier
from backend.ml.confidence_gate import ConfidenceGate
from backend.services.preprocessing_service import PreprocessingService
from backend.services.routing_service import RoutingRuleEngine
from backend.models.enums import TicketStatus, RoutingPath, ReviewStatus
from backend.config.settings import settings

logger = logging.getLogger(__name__)


class TicketProcessor:
    def __init__(self):
        self.classifier = MockMLClassifier()
        self.confidence_gate = ConfidenceGate(
            high_threshold=settings.high_confidence_threshold,
            medium_threshold=settings.medium_confidence_threshold,
        )
        self.preprocessing = PreprocessingService()

    async def process_ticket(self, db: AsyncSession, ticket_id: str) -> bool:
        """Process a single ticket through the complete pipeline"""
        try:
            ticket_repo = TicketRepository(db)
            prediction_repo = PredictionRepository(db)
            routing_repo = RoutingRepository(db)
            review_repo = ReviewRepository(db)
            routing_engine = RoutingRuleEngine(db)

            # Fetch ticket
            ticket = await ticket_repo.get_by_zendesk_id(ticket_id)
            if not ticket:
                logger.warning(f"Ticket {ticket_id} not found")
                return False

            # Update status: preprocessing
            await ticket_repo.update_status(ticket.id, TicketStatus.PREPROCESSING)

            # Preprocess ticket
            processed = self.preprocessing.preprocess(ticket.subject, ticket.description)
            logger.debug(f"Preprocessed ticket {ticket.id}: {processed.word_count} words")

            # Update status: classifying
            await ticket_repo.update_status(ticket.id, TicketStatus.CLASSIFYING)

            # ML Classification
            ml_prediction = await self.classifier.predict(processed.text)
            prediction = await prediction_repo.create(
                ticket_id=ticket.id,
                topic=ml_prediction.topic,
                topic_confidence=ml_prediction.topic_confidence,
                urgency=ml_prediction.urgency,
                urgency_confidence=ml_prediction.urgency_confidence,
                combined_confidence=ml_prediction.combined_confidence,
                model_version=ml_prediction.model_version,
                prediction_latency_ms=ml_prediction.latency_ms,
                raw_scores=ml_prediction.raw_scores,
            )
            logger.info(
                f"Classified {ticket.id}: {ml_prediction.topic} ({ml_prediction.topic_confidence:.2f}), "
                f"{ml_prediction.urgency} ({ml_prediction.urgency_confidence:.2f})"
            )

            # Confidence gate
            confidence_level = self.confidence_gate.evaluate(ml_prediction)
            logger.info(f"Confidence level for {ticket.id}: {confidence_level}")

            # Update status: routing
            await ticket_repo.update_status(ticket.id, TicketStatus.ROUTING)

            # HIGH CONFIDENCE PATH: Use rules directly
            if confidence_level.value == "high":
                routing_decision_dict = await routing_engine.route(
                    topic=ml_prediction.topic,
                    urgency=ml_prediction.urgency,
                    confidence=ml_prediction.combined_confidence,
                )

                routing_decision = await routing_repo.create(
                    ticket_id=ticket.id,
                    prediction_id=prediction.id,
                    routing_path=RoutingPath.HIGH_CONFIDENCE,
                    assigned_team=routing_decision_dict["assigned_team"],
                    assigned_group_id=routing_decision_dict["assigned_group_id"],
                    zendesk_priority=routing_decision_dict["zendesk_priority"],
                    topic_final=ml_prediction.topic,
                    urgency_final=ml_prediction.urgency,
                    confidence_final=ml_prediction.combined_confidence,
                    reason=routing_decision_dict["reason"],
                    rule_applied=routing_decision_dict.get("rule_applied"),
                )

                # Update Zendesk
                await self._update_zendesk(ticket, routing_decision, routing_repo)
                await ticket_repo.update_status(ticket.id, TicketStatus.ROUTED)
                logger.info(f"Routed {ticket.id} (high confidence) to {routing_decision.assigned_team}")

            # MEDIUM/LOW CONFIDENCE PATH: Run LLM agent workflow
            else:
                # Create agent run placeholder (real agents in Phase 5)
                agent_run = AgentRun(
                    id=uuid4(),
                    ticket_id=ticket.id,
                    agent_name="placeholder",
                    input_state={
                        "ticket_id": str(ticket.id),
                        "subject": ticket.subject,
                        "description": ticket.description,
                        "ml_topic": ml_prediction.topic,
                        "ml_urgency": ml_prediction.urgency,
                        "ml_confidence": ml_prediction.combined_confidence,
                    },
                    output_state={
                        "final_topic": ml_prediction.topic,
                        "final_urgency": ml_prediction.urgency,
                        "final_team": None,
                    },
                    duration_ms=0,
                )
                db.add(agent_run)
                await db.commit()

                # For Phase 2, use rules as fallback
                routing_decision_dict = await routing_engine.route(
                    topic=ml_prediction.topic,
                    urgency=ml_prediction.urgency,
                    confidence=ml_prediction.combined_confidence,
                )

                routing_decision = await routing_repo.create(
                    ticket_id=ticket.id,
                    prediction_id=prediction.id,
                    routing_path=RoutingPath.AGENT_WORKFLOW if confidence_level.value == "medium" else RoutingPath.HUMAN_REVIEW,
                    assigned_team=routing_decision_dict["assigned_team"],
                    assigned_group_id=routing_decision_dict["assigned_group_id"],
                    zendesk_priority=routing_decision_dict["zendesk_priority"],
                    topic_final=ml_prediction.topic,
                    urgency_final=ml_prediction.urgency,
                    confidence_final=ml_prediction.combined_confidence,
                    reason=routing_decision_dict["reason"],
                    rule_applied=routing_decision_dict.get("rule_applied"),
                )

                # If LOW confidence, create human review
                if confidence_level.value == "low":
                    await review_repo.create(
                        ticket_id=ticket.id,
                        routing_decision_id=routing_decision.id,
                        reason_for_review="Low confidence classification - agent review needed",
                        ml_topic=ml_prediction.topic,
                        ml_urgency=ml_prediction.urgency,
                        ml_confidence=ml_prediction.combined_confidence,
                        agent_recommendation={
                            "team": routing_decision.assigned_team,
                            "priority": routing_decision.zendesk_priority,
                        },
                    )
                    await ticket_repo.update_status(ticket.id, TicketStatus.HUMAN_REVIEW)
                    logger.info(f"Created human review for {ticket.id} (low confidence)")
                else:
                    # MEDIUM: use agent routing
                    await self._update_zendesk(ticket, routing_decision, routing_repo)
                    await ticket_repo.update_status(ticket.id, TicketStatus.ROUTED)
                    logger.info(f"Routed {ticket.id} (medium confidence via agents) to {routing_decision.assigned_team}")

            # Mark processing complete
            await db.execute(
                "UPDATE tickets SET processing_completed_at = :now WHERE id = :id",
                {"now": datetime.utcnow(), "id": str(ticket.id)},
            )
            await db.commit()
            return True

        except Exception as e:
            logger.error(f"Error processing ticket {ticket_id}: {e}", exc_info=True)
            # Update status to FAILED
            try:
                ticket_repo = TicketRepository(db)
                await ticket_repo.update_status(ticket.id, TicketStatus.FAILED)
            except:
                pass
            return False

    async def _update_zendesk(self, ticket: Ticket, routing_decision, routing_repo) -> bool:
        """Update ticket in Zendesk (mock implementation)"""
        try:
            # In mock mode, always succeeds
            routing_decision.zendesk_updated = True
            await routing_repo.db.commit()
            logger.info(f"Updated Zendesk for ticket {ticket.id}")
            return True
        except Exception as e:
            logger.error(f"Failed to update Zendesk for {ticket.id}: {e}")
            routing_decision.zendesk_update_error = str(e)
            await routing_repo.db.commit()
            return False


async def run_processor():
    """Main processor loop - pulls from mock queue and processes"""
    processor = TicketProcessor()

    # Load routing rules on startup
    async with AsyncSessionLocal() as db:
        routing_engine = RoutingRuleEngine(db)
        await routing_engine.seed_default_rules()
        await routing_engine.load_rules()

    logger.info("Ticket processor started")

    # In mock mode, fetch all unprocessed tickets
    while True:
        try:
            async with AsyncSessionLocal() as db:
                ticket_repo = TicketRepository(db)
                unprocessed, _ = await ticket_repo.list(status=TicketStatus.RECEIVED, limit=10)

                for ticket in unprocessed:
                    await processor.process_ticket(db, ticket.zendesk_ticket_id)

                # Sleep before checking again
                await asyncio.sleep(5)

        except Exception as e:
            logger.error(f"Error in processor loop: {e}", exc_info=True)
            await asyncio.sleep(10)
