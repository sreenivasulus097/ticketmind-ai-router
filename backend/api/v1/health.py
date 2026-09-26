from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from datetime import datetime
from backend.db.session import get_db
from backend.config.settings import settings

router = APIRouter(prefix="/health", tags=["health"])


@router.get("")
async def health_check(db: AsyncSession = Depends(get_db)):
    checks = {
        "database": "ok",
        "queue": "ok",
        "ml_model": "mock",
        "ticketing_provider": settings.ticketing_provider,
        "llm_provider": settings.llm_provider,
    }

    try:
        await db.execute("SELECT 1")
    except Exception as e:
        checks["database"] = f"error: {str(e)}"

    status = "healthy" if all(
        v in ("ok", "mock", "zendesk", "azure_service_bus", "openai", "distilbert")
        for v in checks.values()
    ) else "degraded"

    return {
        "status": status,
        "version": "1.0.0",
        "environment": settings.environment,
        "checks": checks,
        "timestamp": datetime.utcnow().isoformat(),
    }
