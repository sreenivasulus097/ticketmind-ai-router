import logging
import asyncio
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from datetime import datetime
import uuid
from backend.config.settings import settings
from backend.db.session import engine
from backend.db.base import Base
from backend.api.v1 import tickets, reviews, dashboard, health
from backend.worker.processor import run_processor

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)

processor_task = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Application starting up")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    # Start background processor
    global processor_task
    processor_task = asyncio.create_task(run_processor())
    logger.info("Background ticket processor started")

    yield

    logger.info("Application shutting down")
    if processor_task:
        processor_task.cancel()
    await engine.dispose()


app = FastAPI(
    title="Ticket Router API",
    description="Multi-agent customer support ticket classification & routing system",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def add_request_id(request, call_next):
    request_id = request.headers.get("x-request-id", str(uuid.uuid4()))
    response = await call_next(request)
    response.headers["x-request-id"] = request_id
    return response


@app.exception_handler(Exception)
async def global_exception_handler(request, exc):
    logger.error(f"Unhandled exception: {exc}", exc_info=True)
    return JSONResponse(
        status_code=500,
        content={
            "error": "Internal server error",
            "detail": str(exc),
            "timestamp": datetime.utcnow().isoformat(),
        },
    )


@app.get("/")
async def root():
    return {"message": "Ticket Router API", "status": "healthy"}


app.include_router(health.router, prefix="/api/v1")
app.include_router(tickets.router, prefix="/api/v1")
app.include_router(reviews.router, prefix="/api/v1")
app.include_router(dashboard.router, prefix="/api/v1")
