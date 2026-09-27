import logging
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from sqlalchemy import func
from datetime import datetime, timedelta
from db.session import get_db
from db.base import Ticket, TicketPrediction, RoutingDecision, HumanReview, AgentRun, RoutingRule
from models.enums import TicketStatus, ReviewStatus, RoutingPath

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/dashboard", tags=["dashboard"])


@router.get("/overview")
async def get_overview(db: AsyncSession = Depends(get_db)):
    """Get KPI overview of ticket routing"""
    try:
        # Get all tickets
        total_result = await db.execute(select(func.count(Ticket.id)))
        total_tickets = total_result.scalar() or 0

        # Get routed tickets
        routed_result = await db.execute(
            select(func.count(Ticket.id)).where(Ticket.status == TicketStatus.ROUTED)
        )
        routed = routed_result.scalar() or 0

        # Get human reviews
        reviews_pending_result = await db.execute(
            select(func.count(HumanReview.id)).where(HumanReview.status == ReviewStatus.PENDING)
        )
        reviews_pending = reviews_pending_result.scalar() or 0

        reviews_total_result = await db.execute(select(func.count(HumanReview.id)))
        reviews_total = reviews_total_result.scalar() or 0

        # Get failed
        failed_result = await db.execute(
            select(func.count(Ticket.id)).where(Ticket.status == TicketStatus.FAILED)
        )
        failed = failed_result.scalar() or 0

        # Get last 24h and 7d
        now = datetime.utcnow()
        day_ago = now - timedelta(hours=24)
        week_ago = now - timedelta(days=7)

        last_24h_result = await db.execute(
            select(func.count(Ticket.id)).where(Ticket.created_at >= day_ago)
        )
        tickets_24h = last_24h_result.scalar() or 0

        last_7d_result = await db.execute(
            select(func.count(Ticket.id)).where(Ticket.created_at >= week_ago)
        )
        tickets_7d = last_7d_result.scalar() or 0

        # Calculate rates
        auto_routing_rate = (routed / total_tickets * 100) if total_tickets > 0 else 0
        human_override_rate = (reviews_total / total_tickets * 100) if total_tickets > 0 else 0

        # Get average latency
        latency_result = await db.execute(
            select(func.avg(TicketPrediction.prediction_latency_ms))
        )
        avg_latency = latency_result.scalar() or 0

        return {
            "total_tickets": total_tickets,
            "auto_routed": routed,
            "agent_assisted": 0,  # Would need agent tracking
            "human_review_pending": reviews_pending,
            "human_review_total": reviews_total,
            "failed": failed,
            "auto_routing_rate": round(auto_routing_rate, 2),
            "human_override_rate": round(human_override_rate, 2),
            "avg_processing_latency_ms": round(avg_latency, 2),
            "tickets_last_24h": tickets_24h,
            "tickets_last_7d": tickets_7d,
        }
    except Exception as e:
        logger.error(f"Error getting overview: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/routing")
async def get_routing(db: AsyncSession = Depends(get_db)):
    """Get routing distribution analytics"""
    try:
        # By topic
        topic_result = await db.execute(
            select(TicketPrediction.topic, func.count(TicketPrediction.id).label("count"))
            .group_by(TicketPrediction.topic)
            .order_by(func.count(TicketPrediction.id).desc())
        )
        topic_rows = topic_result.all() or []
        total_predictions = sum(row[1] for row in topic_rows)

        by_topic = [
            {
                "topic": row[0],
                "count": row[1],
                "percentage": round(row[1] / total_predictions * 100, 2) if total_predictions > 0 else 0,
            }
            for row in topic_rows
        ]

        # By urgency
        urgency_result = await db.execute(
            select(TicketPrediction.urgency, func.count(TicketPrediction.id).label("count"))
            .group_by(TicketPrediction.urgency)
            .order_by(func.count(TicketPrediction.id).desc())
        )
        urgency_rows = urgency_result.all() or []

        by_urgency = [
            {
                "urgency": row[0],
                "count": row[1],
                "percentage": round(row[1] / total_predictions * 100, 2) if total_predictions > 0 else 0,
            }
            for row in urgency_rows
        ]

        # By team
        team_result = await db.execute(
            select(RoutingDecision.assigned_team, func.count(RoutingDecision.id).label("count"))
            .group_by(RoutingDecision.assigned_team)
            .order_by(func.count(RoutingDecision.id).desc())
        )
        team_rows = team_result.all() or []
        total_decisions = sum(row[1] for row in team_rows)

        by_team = [
            {
                "team": row[0],
                "count": row[1],
                "percentage": round(row[1] / total_decisions * 100, 2) if total_decisions > 0 else 0,
            }
            for row in team_rows
        ]

        # By routing path
        path_result = await db.execute(
            select(RoutingDecision.routing_path, func.count(RoutingDecision.id).label("count"))
            .group_by(RoutingDecision.routing_path)
        )
        path_rows = path_result.all() or []

        by_path = [
            {
                "path": row[0],
                "count": row[1],
                "percentage": round(row[1] / total_decisions * 100, 2) if total_decisions > 0 else 0,
            }
            for row in path_rows
        ]

        # Confidence distribution
        confidence_distribution = [
            {
                "range": "0-60%",
                "count": len([p for p in await db.execute(select(TicketPrediction)) if p.combined_confidence < 0.60]),
            },
            {
                "range": "60-85%",
                "count": len(
                    [
                        p
                        for p in await db.execute(select(TicketPrediction))
                        if 0.60 <= p.combined_confidence < 0.85
                    ]
                ),
            },
            {
                "range": "85-100%",
                "count": len(
                    [
                        p
                        for p in await db.execute(select(TicketPrediction))
                        if p.combined_confidence >= 0.85
                    ]
                ),
            },
        ]

        return {
            "by_topic": by_topic,
            "by_urgency": by_urgency,
            "by_team": by_team,
            "by_path": by_path,
            "confidence_distribution": confidence_distribution,
        }
    except Exception as e:
        logger.error(f"Error getting routing analytics: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/ai-performance")
async def get_ai_performance(db: AsyncSession = Depends(get_db)):
    """Get AI model performance metrics"""
    try:
        # Get all predictions
        pred_result = await db.execute(select(TicketPrediction))
        predictions = pred_result.scalars().all() or []

        if not predictions:
            return {
                "model_version": "mock-1.0.0",
                "avg_topic_confidence": 0.0,
                "avg_urgency_confidence": 0.0,
                "avg_combined_confidence": 0.0,
                "high_confidence_rate": 0.0,
                "medium_confidence_rate": 0.0,
                "low_confidence_rate": 0.0,
                "human_correction_rate": 0.0,
                "topic_accuracy_from_corrections": 0.0,
            }

        avg_topic_conf = sum(p.topic_confidence for p in predictions) / len(predictions)
        avg_urgency_conf = sum(p.urgency_confidence for p in predictions) / len(predictions)
        avg_combined_conf = sum(p.combined_confidence for p in predictions) / len(predictions)

        high_conf_count = len([p for p in predictions if p.combined_confidence >= 0.85])
        medium_conf_count = len([p for p in predictions if 0.60 <= p.combined_confidence < 0.85])
        low_conf_count = len([p for p in predictions if p.combined_confidence < 0.60])

        # Get corrections
        corrections_result = await db.execute(
            select(func.count(HumanReview.id)).where(HumanReview.status == ReviewStatus.MODIFIED)
        )
        corrections = corrections_result.scalar() or 0

        correction_rate = (corrections / len(predictions) * 100) if predictions else 0

        return {
            "model_version": predictions[0].model_version if predictions else "mock-1.0.0",
            "avg_topic_confidence": round(avg_topic_conf, 4),
            "avg_urgency_confidence": round(avg_urgency_conf, 4),
            "avg_combined_confidence": round(avg_combined_conf, 4),
            "high_confidence_rate": round(high_conf_count / len(predictions) * 100, 2),
            "medium_confidence_rate": round(medium_conf_count / len(predictions) * 100, 2),
            "low_confidence_rate": round(low_conf_count / len(predictions) * 100, 2),
            "human_correction_rate": round(correction_rate, 2),
            "topic_accuracy_from_corrections": 0.0,  # Would need training labels
        }
    except Exception as e:
        logger.error(f"Error getting AI performance: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/agent-performance")
async def get_agent_performance(db: AsyncSession = Depends(get_db)):
    """Get agent execution metrics and LLM cost tracking"""
    try:
        agent_runs_result = await db.execute(select(AgentRun))
        agent_runs = agent_runs_result.scalars().all() or []

        if not agent_runs:
            return {
                "total_agent_runs": 0,
                "avg_agent_duration_ms": 0.0,
                "total_llm_tokens": 0,
                "total_llm_cost_usd": 0.0,
                "avg_tokens_per_ticket": 0.0,
                "agent_breakdown": [],
            }

        total_runs = len(agent_runs)
        avg_duration = sum(r.duration_ms for r in agent_runs) / total_runs if agent_runs else 0
        total_tokens = sum(r.llm_tokens_used or 0 for r in agent_runs)
        total_cost = sum(r.llm_cost_usd or 0.0 for r in agent_runs)

        # Get unique tickets with agent runs
        tickets_with_agents_result = await db.execute(
            select(func.count(func.distinct(AgentRun.ticket_id)))
        )
        tickets_with_agents = tickets_with_agents_result.scalar() or 1

        # Breakdown by agent name
        agent_names = {}
        for run in agent_runs:
            if run.agent_name not in agent_names:
                agent_names[run.agent_name] = {
                    "run_count": 0,
                    "total_duration": 0,
                    "error_count": 0,
                }
            agent_names[run.agent_name]["run_count"] += 1
            agent_names[run.agent_name]["total_duration"] += run.duration_ms
            if run.error:
                agent_names[run.agent_name]["error_count"] += 1

        agent_breakdown = [
            {
                "agent_name": name,
                "run_count": data["run_count"],
                "avg_duration_ms": data["total_duration"] / data["run_count"],
                "error_rate": round(data["error_count"] / data["run_count"] * 100, 2),
            }
            for name, data in agent_names.items()
        ]

        return {
            "total_agent_runs": total_runs,
            "avg_agent_duration_ms": round(avg_duration, 2),
            "total_llm_tokens": total_tokens,
            "total_llm_cost_usd": round(total_cost, 4),
            "avg_tokens_per_ticket": round(total_tokens / tickets_with_agents, 2),
            "agent_breakdown": agent_breakdown,
        }
    except Exception as e:
        logger.error(f"Error getting agent performance: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/rules")
async def get_routing_rules(db: AsyncSession = Depends(get_db)):
    """Get all active routing rules"""
    try:
        stmt = select(RoutingRule).where(RoutingRule.is_active == True).order_by(RoutingRule.priority_order)
        result = await db.execute(stmt)
        rules = result.scalars().all() or []

        return {
            "routing_rules": [
                {
                    "id": str(rule.id),
                    "name": rule.name,
                    "topic": rule.topic,
                    "urgency": rule.urgency,
                    "assigned_team": rule.assigned_team,
                    "assigned_group_id": rule.assigned_group_id,
                    "zendesk_priority": rule.zendesk_priority,
                    "priority_order": rule.priority_order,
                    "is_active": rule.is_active,
                }
                for rule in rules
            ]
        }
    except Exception as e:
        logger.error(f"Error getting routing rules: {e}")
        raise HTTPException(status_code=500, detail=str(e))
