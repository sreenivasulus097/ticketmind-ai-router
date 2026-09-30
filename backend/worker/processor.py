import asyncio
import logging
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from datetime import datetime
from uuid import uuid4

from db.session import AsyncSessionLocal
from db.base import Ticket, AgentRun
from db.repositories.ticket_repository import TicketRepository
from db.repositories.prediction_repository import PredictionRepository
from db.repositories.routing_repository import RoutingRepository
from db.repositories.review_repository import ReviewRepository
from db.repositories.team_repository import TeamRepository
from ml.mock_classifier import MockMLClassifier
from ml.confidence_gate import ConfidenceGate
from services.preprocessing_service import PreprocessingService
from services.routing_service import RoutingRuleEngine
from models.enums import TicketStatus, RoutingPath, ReviewStatus
from config.settings import settings
from agents.orchestrator import AgentOrchestrator
from agents.state import AgentState

logger = logging.getLogger(__name__)


class TicketProcessor:
    def __init__(self):
        self.classifier = MockMLClassifier()
        self.confidence_gate = ConfidenceGate(
            high_threshold=settings.high_confidence_threshold,
            medium_threshold=settings.medium_confidence_threshold,
        )
        self.preprocessing = PreprocessingService()

        # Initialize queue provider
        if settings.queue_provider == "azure_service_bus":
            from providers.queue.azure_service_bus import AzureServiceBusProvider
            self.queue_provider = AzureServiceBusProvider()
        else:
            from providers.queue.mock import MockQueueProvider
            self.queue_provider = MockQueueProvider()

        # Initialize ticketing provider
        if settings.ticketing_provider == "zendesk":
            from providers.ticketing.zendesk import ZendeskProvider
            self.ticketing_provider = ZendeskProvider()
        else:
            from providers.ticketing.mock import MockTicketingProvider
            self.ticketing_provider = MockTicketingProvider()

        # Initialize LLM provider for agent workflow - MUST USE REAL LLM
        logger.info(f"LLM Provider Setting: {settings.llm_provider}")
        logger.info(f"OpenAI API Key Present: {bool(settings.openai_api_key)}")
        logger.info(f"LLM API Key Present: {bool(settings.llm_api_key)}")

        # Try to use OpenAI first
        openai_initialized = False
        try:
            import os
            from providers.llm.openai import OpenAIProvider

            # Check for API key in either openai_api_key or llm_api_key
            api_key = settings.openai_api_key or settings.llm_api_key

            if api_key:
                # Set the API key in environment for OpenAI client
                os.environ['OPENAI_API_KEY'] = api_key
                logger.info("✅ API key configured from settings")

                self.llm_provider = OpenAIProvider()
                openai_initialized = True
                logger.info("✅ Successfully initialized OpenAI LLM provider")
                logger.info(f"   Model: {settings.openai_model}")
            else:
                logger.error("❌ No LLM API key found")
                logger.error("   Set OPENAI_API_KEY or LLM_API_KEY environment variable")
                raise ValueError("LLM API key not configured")
        except ImportError as e:
            logger.error(f"❌ OpenAI package not installed: {e}")
            logger.error("   Install with: pip install openai")
            raise
        except ValueError as e:
            logger.error(f"❌ OpenAI initialization failed: {e}")
            raise
        except Exception as e:
            logger.error(f"❌ Unexpected error initializing OpenAI: {e}")
            raise

        if not openai_initialized:
            raise RuntimeError("Failed to initialize OpenAI LLM provider - cannot proceed with agent workflow")

        # Agent orchestrator will be initialized per-ticket with DB session
        self.orchestrator = None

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
            # Save prediction ID immediately before session might expire
            prediction_id = prediction.id

            logger.info(
                f"Classified {ticket.id}: {ml_prediction.topic} ({ml_prediction.topic_confidence:.2f}), "
                f"{ml_prediction.urgency} ({ml_prediction.urgency_confidence:.2f})"
            )

            # Confidence gate evaluation
            confidence_level = self.confidence_gate.evaluate(ml_prediction)
            logger.info(
                f"Confidence gate for {ticket.id}: {confidence_level.value} "
                f"(combined_confidence={ml_prediction.combined_confidence:.2f})"
            )

            # Update status: routing
            await ticket_repo.update_status(ticket.id, TicketStatus.ROUTING)

            # HIGH CONFIDENCE PATH: Direct routing via rules (> 0.85)
            if confidence_level.value == "high":
                logger.info(
                    f"Ticket {ticket.id}: High confidence ({ml_prediction.combined_confidence:.2f}), "
                    f"using direct routing rules"
                )

                # Use routing rules for high confidence
                routing_decision_dict = await routing_engine.route(
                    topic=ml_prediction.topic,
                    urgency=ml_prediction.urgency,
                    confidence=ml_prediction.combined_confidence,
                )

                routing_decision = await routing_repo.create(
                    ticket_id=ticket.id,
                    prediction_id=prediction_id,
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

                # Save routing decision ID and assigned team immediately
                routing_decision_id = routing_decision.id
                assigned_team = routing_decision.assigned_team

                # Update Zendesk and mark as routed
                await self._update_zendesk(db, ticket, routing_decision)
                await ticket_repo.update_status(ticket.id, TicketStatus.ROUTED)
                logger.info(
                    f"Routed {ticket.id} (high confidence: {ml_prediction.combined_confidence:.2f}) "
                    f"to {assigned_team}"
                )

            # LOW/MEDIUM CONFIDENCE PATH: Run 6-agent LLM workflow
            else:
                logger.info(
                    f"Ticket {ticket.id}: Low/Medium confidence ({ml_prediction.combined_confidence:.2f}), "
                    f"running 6-agent LLM workflow"
                )

                import time
                start_time = time.time()
                needs_human_review = False
                human_review_reason = None
                agent_state = None

                try:
                    # Create orchestrator with DB session
                    orchestrator = AgentOrchestrator(self.llm_provider, db)

                    # Prepare initial state for agent workflow
                    agent_state: AgentState = {
                        "ticket_id": str(ticket.id),
                        "ticket_subject": ticket.subject,
                        "ticket_description": ticket.description,
                        "ticket_requester_email": ticket.requester_email,
                        "ticket_channel": ticket.channel or "unknown",
                        "ml_topic": ml_prediction.topic,
                        "ml_urgency": ml_prediction.urgency,
                        "ml_topic_confidence": ml_prediction.topic_confidence,
                        "ml_urgency_confidence": ml_prediction.urgency_confidence,
                        "ml_combined_confidence": ml_prediction.combined_confidence,
                        "confidence_level": confidence_level.value,
                        "ticket_analysis": None,
                        "topic_analysis": None,
                        "urgency_analysis": None,
                        "policy_context": None,
                        "routing_proposal": None,
                        "validation_result": None,
                        "final_topic": None,
                        "final_urgency": None,
                        "final_team": None,
                        "final_group_id": None,
                        "final_priority": None,
                        "final_confidence": None,
                        "final_reason": None,
                        "needs_human_review": False,
                        "human_review_reason": None,
                        "agent_trace": [],
                        "errors": [],
                        "llm_tokens_total": 0,
                        "llm_cost_total_usd": 0.0,
                    }

                    # Run 6-agent workflow
                    agent_state = await orchestrator.run_workflow(agent_state)

                    # Extract agent decision
                    needs_human_review = agent_state.get("needs_human_review", False)
                    human_review_reason = agent_state.get("human_review_reason")

                    duration_ms = int((time.time() - start_time) * 1000)

                    # Record agent run with actual results
                    agent_run = AgentRun(
                        id=uuid4(),
                        ticket_id=ticket.id,
                        agent_name="AgentOrchestrator",
                        input_state=agent_state,
                        output_state={
                            "final_topic": agent_state.get("final_topic") or ml_prediction.topic,
                            "final_urgency": agent_state.get("final_urgency") or ml_prediction.urgency,
                            "final_team": agent_state.get("final_team"),
                            "needs_human_review": needs_human_review,
                            "human_review_reason": human_review_reason,
                            "agents_executed": len(agent_state.get("agent_trace", [])),
                            "errors_count": len(agent_state.get("errors", [])),
                        },
                        llm_tokens_used=agent_state.get("llm_tokens_total", 0),
                        llm_cost_usd=agent_state.get("llm_cost_total_usd", 0.0),
                        duration_ms=duration_ms,
                    )
                    db.add(agent_run)

                    logger.info(
                        f"[AGENT WORKFLOW] Completed for {ticket.id}: "
                        f"agents={len(agent_state.get('agent_trace', []))}, "
                        f"tokens={agent_state.get('llm_tokens_total', 0)}, "
                        f"cost=${agent_state.get('llm_cost_total_usd', 0):.4f}, "
                        f"duration={duration_ms}ms, "
                        f"needs_human_review={needs_human_review}"
                    )

                except Exception as e:
                    logger.error(f"[AGENT WORKFLOW ERROR] Failed for {ticket.id}: {e}")
                    duration_ms = int((time.time() - start_time) * 1000)
                    needs_human_review = True
                    human_review_reason = f"Agent workflow error: {str(e)[:100]}"

                    # Record agent run error
                    agent_run = AgentRun(
                        id=uuid4(),
                        ticket_id=ticket.id,
                        agent_name="AgentOrchestrator",
                        input_state={},
                        output_state={},
                        error=str(e),
                        duration_ms=duration_ms,
                    )
                    db.add(agent_run)

                # Now handle the agent decision
                if needs_human_review:
                    # Agents decided this needs human review
                    logger.info(
                        f"Ticket {ticket.id}: Agents recommend human review - {human_review_reason}"
                    )

                    # Get general team group ID from routing engine (settings or database)
                    general_group_id = routing_engine.get_numeric_group_id("General Inquiries")
                    if general_group_id == 0:
                        # Fallback to database if settings not configured
                        team_repo = TeamRepository(db)
                        general_team = await team_repo.get_by_name("General Inquiries")
                        general_group_id = general_team.zendesk_group_id if general_team else 0

                    # Create routing decision for human review path
                    routing_decision = await routing_repo.create(
                        ticket_id=ticket.id,
                        prediction_id=prediction_id,
                        routing_path=RoutingPath.HUMAN_REVIEW,
                        assigned_team="human_review",
                        assigned_group_id=general_group_id,
                        zendesk_priority="normal",
                        topic_final=agent_state.get("final_topic") or ml_prediction.topic if agent_state else ml_prediction.topic,
                        urgency_final=agent_state.get("final_urgency") or ml_prediction.urgency if agent_state else ml_prediction.urgency,
                        confidence_final=ml_prediction.combined_confidence,
                        reason=human_review_reason or "Agents recommend human review",
                        rule_applied=None,
                    )

                    # Check if review already exists for this ticket
                    existing_review = await review_repo.get_pending_by_ticket(ticket.id)

                    if not existing_review:
                        # Create human review record
                        await review_repo.create(
                            ticket_id=ticket.id,
                            routing_decision_id=routing_decision.id,
                            reason_for_review=human_review_reason or "Agent recommendation",
                            ml_topic=ml_prediction.topic,
                            ml_urgency=ml_prediction.urgency,
                            ml_confidence=ml_prediction.combined_confidence,
                            agent_recommendation={
                                "final_topic": agent_state.get("final_topic") if agent_state else None,
                                "final_urgency": agent_state.get("final_urgency") if agent_state else None,
                                "final_team": agent_state.get("final_team") if agent_state else None,
                                "reason": human_review_reason,
                            },
                        )
                        logger.info(f"Created human review for {ticket.id} (agent recommendation)")
                    else:
                        logger.info(f"Review already exists for {ticket.id}, skipping duplicate creation")

                    await ticket_repo.update_status(ticket.id, TicketStatus.HUMAN_REVIEW)
                    logger.info(f"Sent {ticket.id} to human review based on agent decision")

                else:
                    # Agents are confident - route the ticket
                    final_team = agent_state.get("final_team") if agent_state else None

                    # If agents didn't provide team, use routing rules
                    if not final_team:
                        routing_decision_dict = await routing_engine.route(
                            topic=agent_state.get("final_topic") or ml_prediction.topic if agent_state else ml_prediction.topic,
                            urgency=agent_state.get("final_urgency") or ml_prediction.urgency if agent_state else ml_prediction.urgency,
                            confidence=ml_prediction.combined_confidence,
                        )
                        final_team = routing_decision_dict["assigned_team"]
                        final_group_id = routing_decision_dict["assigned_group_id"]
                        zendesk_priority = routing_decision_dict["zendesk_priority"]
                        reason = routing_decision_dict["reason"]
                    else:
                        # Use agent's team assignment
                        routing_decision_dict = await routing_engine.route(
                            topic=agent_state.get("final_topic") or ml_prediction.topic,
                            urgency=agent_state.get("final_urgency") or ml_prediction.urgency,
                            confidence=ml_prediction.combined_confidence,
                        )
                        final_group_id = routing_decision_dict["assigned_group_id"]
                        zendesk_priority = routing_decision_dict["zendesk_priority"]
                        reason = f"Agent routing: {agent_state.get('final_reason', 'LLM analysis')}"

                    # Create routing decision
                    routing_decision = await routing_repo.create(
                        ticket_id=ticket.id,
                        prediction_id=prediction_id,
                        routing_path=RoutingPath.AGENT_WORKFLOW,
                        assigned_team=final_team,
                        assigned_group_id=final_group_id,
                        zendesk_priority=zendesk_priority,
                        topic_final=agent_state.get("final_topic") or ml_prediction.topic if agent_state else ml_prediction.topic,
                        urgency_final=agent_state.get("final_urgency") or ml_prediction.urgency if agent_state else ml_prediction.urgency,
                        confidence_final=ml_prediction.combined_confidence,
                        reason=reason,
                        rule_applied=None,
                    )

                    # Update Zendesk and mark as routed
                    await self._update_zendesk(db, ticket, routing_decision)
                    await ticket_repo.update_status(ticket.id, TicketStatus.ROUTED)
                    logger.info(
                        f"Routed {ticket.id} ({confidence_level.value} confidence: {ml_prediction.combined_confidence:.2f}) "
                        f"to {final_team} (via agent workflow)"
                    )

            # Mark processing complete
            ticket.processing_completed_at = datetime.utcnow()
            await db.commit()
            return True

        except Exception as e:
            logger.error(f"Error processing ticket {ticket_id}: {e}", exc_info=True)
            # Update status to FAILED
            try:
                if 'ticket' in locals() and ticket:
                    ticket_repo = TicketRepository(db)
                    await ticket_repo.update_status(ticket.id, TicketStatus.FAILED)
                    logger.info(f"Marked ticket {ticket.id} as FAILED")
            except Exception as status_error:
                logger.warning(f"Could not update ticket status to FAILED: {status_error}")
            return False

    async def _update_zendesk(self, db: AsyncSession, ticket: Ticket, routing_decision) -> bool:
        """Update ticket in Zendesk with routing decision"""
        zendesk_ticket_id = ticket.zendesk_ticket_id
        routing_repo = RoutingRepository(db)

        try:
            logger.info(
                f"[ZENDESK UPDATE] Updating ticket {zendesk_ticket_id} "
                f"→ group {routing_decision.assigned_group_id} "
                f"priority {routing_decision.zendesk_priority}"
            )

            # Step 1: Assign group and priority
            assign_success = await self.ticketing_provider.assign_ticket(
                ticket_id=zendesk_ticket_id,
                group_id=routing_decision.assigned_group_id,
                priority=routing_decision.zendesk_priority
            )

            if not assign_success:
                logger.error(
                    f"[ZENDESK UPDATE] ❌ assign_ticket returned False for {zendesk_ticket_id}"
                )
                routing_decision.zendesk_updated = False
                routing_decision.zendesk_update_error = "assign_ticket failed"
                await db.commit()
                return False

            # Step 2: Add internal note with AI decision
            note = (
                f"=== AI ROUTING DECISION ===\n"
                f"Topic      : {routing_decision.topic_final}\n"
                f"Urgency    : {routing_decision.urgency_final}\n"
                f"Confidence : {round(routing_decision.confidence_final * 100, 1)}%\n"
                f"Team       : {routing_decision.assigned_team}\n"
                f"Path       : {routing_decision.routing_path}\n"
                f"Reason     : {routing_decision.reason}\n"
                f"==========================="
            )

            comment_success = await self.ticketing_provider.add_comment(
                ticket_id=zendesk_ticket_id,
                body=note,
                public=False
            )

            if not comment_success:
                logger.warning(
                    f"[ZENDESK UPDATE] ⚠️  add_comment returned False for {zendesk_ticket_id}, "
                    f"but assignment succeeded"
                )

            # Step 3: Update zendesk_updated = True in DB
            routing_decision.zendesk_updated = True
            routing_decision.zendesk_update_error = None
            await db.commit()

            logger.info(
                f"[ZENDESK UPDATE] ✅ Success: ticket {zendesk_ticket_id} "
                f"assigned to {routing_decision.assigned_team}"
            )
            return True

        except Exception as e:
            logger.error(
                f"[ZENDESK UPDATE] ❌ Exception for ticket {zendesk_ticket_id}: {str(e)}"
            )
            try:
                routing_decision.zendesk_updated = False
                routing_decision.zendesk_update_error = str(e)[:255]
                await db.commit()
            except Exception as db_error:
                logger.error(f"[ZENDESK UPDATE] Failed to update DB error status: {db_error}")
            return False

    async def start(self):
        """Start consuming messages from the queue continuously"""
        logger.info("=" * 80)
        logger.info("QUEUE CONSUMER STARTED")
        logger.info("=" * 80)
        logger.info(f"Listening to queue: {settings.azure_service_bus_queue_name}")
        logger.info("Waiting for messages...")
        logger.info("=" * 80)

        while True:
            try:
                # Receive messages from queue
                messages = await self.queue_provider.receive_messages(
                    queue_name=settings.azure_service_bus_queue_name,
                    max_messages=10,
                    max_wait_time=5
                )

                if messages:
                    logger.info(f"Processing {len(messages)} messages from queue")

                    for message in messages:
                        message_id = None
                        zendesk_id = None
                        try:
                            message_body = message.get('body', {})
                            ticket_id = message_body.get('ticket_id')
                            zendesk_id = message_body.get('zendesk_ticket_id')
                            message_id = message.get('id', 'unknown')

                            logger.info(f"Processing message: ticket_id={ticket_id}, zendesk_id={zendesk_id}")

                            # Process the ticket
                            async with AsyncSessionLocal() as db:
                                success = await self.process_ticket(db, zendesk_id)

                            # Complete the message (delete from queue)
                            if success:
                                try:
                                    await self.queue_provider.complete_message(
                                        message_id=message_id,
                                        message_obj=message.get('message_obj')
                                    )
                                    logger.info(f"✅ Completed message for ticket {zendesk_id}")
                                except Exception as complete_error:
                                    logger.error(f"Failed to complete message {message_id}: {complete_error}")
                            else:
                                logger.warning(f"⚠️  Processing failed for ticket {zendesk_id}, moving to dead-letter")
                                try:
                                    await self.queue_provider.dead_letter_message(
                                        message_id=message_id,
                                        reason=f"Processing failed for zendesk ticket {zendesk_id}",
                                        message_obj=message.get('message_obj')
                                    )
                                    logger.info(f"Message {message_id} moved to dead-letter")
                                except Exception as dl_error:
                                    logger.error(f"Failed to dead-letter message {message_id}: {dl_error}", exc_info=True)

                        except Exception as e:
                            logger.error(f"Error processing message {message_id}: {str(e)}", exc_info=True)
                            try:
                                if message_id and message.get('message_obj'):
                                    await self.queue_provider.dead_letter_message(
                                        message_id=message_id,
                                        reason=f"Exception during processing: {str(e)[:100]}",
                                        message_obj=message.get('message_obj')
                                    )
                                    logger.info(f"Message {message_id} moved to dead-letter due to exception")
                            except Exception as dl_error:
                                logger.error(f"Failed to dead-letter message {message_id}: {dl_error}", exc_info=True)
                else:
                    # No messages, wait before checking again
                    await asyncio.sleep(5)

            except Exception as e:
                logger.error(f"Error in queue consumer: {str(e)}", exc_info=True)
                await asyncio.sleep(5)


async def run_processor():
    """Main processor - starts queue consumer and loads routing rules"""
    processor = TicketProcessor()

    # Load routing rules and teams on startup
    async with AsyncSessionLocal() as db:
        routing_engine = RoutingRuleEngine(db)
        await routing_engine.seed_default_rules()

        # Log teams configuration
        team_repo = TeamRepository(db)
        teams = await team_repo.get_all_active()
        logger.info("=" * 80)
        logger.info("TEAM CONFIGURATION (from database)")
        logger.info("=" * 80)
        for team in teams:
            logger.info(f"{team.name}: {team.zendesk_group_id}")
        logger.info("=" * 80)

        await routing_engine.load_rules()

    # Start consuming from queue
    await processor.start()
