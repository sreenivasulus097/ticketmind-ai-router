from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from backend.db.session import get_db

router = APIRouter(prefix="/dashboard", tags=["dashboard"])


@router.get("/overview")
async def get_overview(db: AsyncSession = Depends(get_db)):
    return {
        "total_tickets": 0,
        "auto_routed": 0,
        "agent_assisted": 0,
        "human_review_pending": 0,
        "human_review_total": 0,
        "failed": 0,
        "auto_routing_rate": 0.0,
        "human_override_rate": 0.0,
        "avg_processing_latency_ms": 0.0,
        "tickets_last_24h": 0,
        "tickets_last_7d": 0,
    }


@router.get("/routing")
async def get_routing(db: AsyncSession = Depends(get_db)):
    return {
        "by_topic": [],
        "by_urgency": [],
        "by_team": [],
        "by_path": [],
        "confidence_distribution": [],
    }


@router.get("/ai-performance")
async def get_ai_performance(db: AsyncSession = Depends(get_db)):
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


@router.get("/agent-performance")
async def get_agent_performance(db: AsyncSession = Depends(get_db)):
    return {
        "total_agent_runs": 0,
        "avg_agent_duration_ms": 0.0,
        "total_llm_tokens": 0,
        "total_llm_cost_usd": 0.0,
        "avg_tokens_per_ticket": 0.0,
        "agent_breakdown": [],
    }
