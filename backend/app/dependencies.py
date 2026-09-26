from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession
from backend.db.session import get_db
from backend.config.settings import settings


async def get_settings():
    return settings
