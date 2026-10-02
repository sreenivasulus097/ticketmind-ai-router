#!/usr/bin/env python
"""Seed teams and routing rules with actual Zendesk group IDs."""
import asyncio
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker
from db.base import Base
from services.routing_service import RoutingRuleEngine
from config.settings import settings

async def seed_data():
    engine = create_async_engine(settings.database_url)
    async_session = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

    async with async_session() as session:
        routing_engine = RoutingRuleEngine(session)

        print("=" * 80)
        print("SEEDING TEAMS AND ROUTING RULES")
        print("=" * 80)
        print()
        print("Using Zendesk Group IDs from .env:")
        print(f"  Fraud Team:        {settings.zendesk_fraud_group_id}")
        print(f"  Technical Support: {settings.zendesk_technical_group_id}")
        print(f"  Billing Team:      {settings.zendesk_billing_group_id}")
        print(f"  Account Management: {settings.zendesk_account_group_id}")
        print(f"  General Inquiries: {settings.zendesk_general_group_id}")
        print()

        await routing_engine.seed_default_rules()

        print("=" * 80)
        print("✅ SEEDING COMPLETE")
        print("=" * 80)

if __name__ == '__main__':
    asyncio.run(seed_data())
