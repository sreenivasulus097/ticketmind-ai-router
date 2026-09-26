import logging
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from datetime import datetime
from backend.db.session import get_db
from backend.config.settings import settings

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/health", tags=["health"])


@router.get("")
async def health_check(db: AsyncSession = Depends(get_db)):
    """System health check with dependency status"""
    checks = {
        "database": "unknown",
        "queue": settings.queue_provider,
        "ml_model": settings.ml_provider,
        "ticketing_provider": settings.ticketing_provider,
        "llm_provider": settings.llm_provider,
    }

    # Check database
    try:
        await db.execute("SELECT 1")
        checks["database"] = "ok"
    except Exception as e:
        logger.error(f"Database check failed: {e}")
        checks["database"] = f"error"

    # Determine overall status
    critical_checks = ["database", "queue"]
    is_healthy = all(
        v in ("ok", "mock", "zendesk", "azure_service_bus", "openai", "distilbert", "azure_service_bus")
        for check, v in checks.items()
    )

    status = "healthy" if is_healthy else "degraded" if checks.get("database") == "ok" else "unhealthy"

    return {
        "status": status,
        "version": "1.0.0",
        "environment": settings.environment,
        "checks": checks,
        "timestamp": datetime.utcnow().isoformat(),
    }
