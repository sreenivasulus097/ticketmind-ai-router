from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession
from db.session import get_db
from config.settings import settings
from providers.queue.base import BaseQueueProvider
from providers.queue.mock import MockQueueProvider
from providers.queue.azure_service_bus import AzureServiceBusProvider
import logging

logger = logging.getLogger(__name__)


async def get_settings():
    return settings


def get_queue_provider() -> BaseQueueProvider:
    """Get queue provider based on environment configuration"""
    queue_provider = settings.queue_provider.lower()

    if queue_provider == "azure_service_bus":
        logger.info("Using Azure Service Bus provider")
        return AzureServiceBusProvider()
    elif queue_provider == "mock":
        logger.info("Using Mock queue provider")
        return MockQueueProvider()
    else:
        logger.warning(f"Unknown queue provider: {queue_provider}, defaulting to mock")
        return MockQueueProvider()
