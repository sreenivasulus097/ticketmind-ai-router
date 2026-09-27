#!/usr/bin/env python
"""Fix routing rules with correct Zendesk group IDs"""

import asyncio
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from db.session import AsyncSessionLocal
from db.base import RoutingRule
from sqlalchemy.future import select
from sqlalchemy import update
from config.settings import settings


async def fix_rules():
    print("\n" + "=" * 80)
    print("FIXING ROUTING RULES WITH CORRECT ZENDESK GROUP IDS")
    print("=" * 80)

    # Map text group IDs to real Zendesk group IDs
    group_id_map = {
        "fraud-group-001": settings.zendesk_fraud_group_id,
        "technical-group-001": settings.zendesk_technical_group_id,
        "billing-group-001": settings.zendesk_billing_group_id,
        "account-group-001": settings.zendesk_account_group_id,
        "general-group-001": settings.zendesk_general_group_id,
    }

    print("\nMapping:")
    print("-" * 80)
    for text_id, real_id in group_id_map.items():
        print(f"  {text_id:<25} → {real_id}")

    async with AsyncSessionLocal() as db:
        # Get all rules
        stmt = select(RoutingRule)
        result = await db.execute(stmt)
        rules = result.scalars().all()

        print(f"\nUpdating {len(rules)} routing rules...")
        print("-" * 80)

        for rule in rules:
            old_group_id = rule.assigned_group_id
            if old_group_id in group_id_map:
                new_group_id = group_id_map[old_group_id]

                # Update the rule
                update_stmt = (
                    update(RoutingRule)
                    .where(RoutingRule.id == rule.id)
                    .values(assigned_group_id=new_group_id)
                )
                await db.execute(update_stmt)

                print(f"✓ {rule.name:<25} : {old_group_id:<20} → {new_group_id}")

        await db.commit()

        print("\n" + "=" * 80)
        print("✅ ALL ROUTING RULES UPDATED")
        print("=" * 80)

        # Verify
        print("\nVerifying updates:")
        print("-" * 80)
        result = await db.execute(select(RoutingRule))
        rules = result.scalars().all()

        for rule in rules:
            is_int = str(rule.assigned_group_id).isdigit()
            status = "✅" if is_int else "❌"
            print(
                f"{status} {rule.name:<25} : {rule.assigned_group_id} (type: {'integer' if is_int else 'text'})"
            )

    print("\n" + "=" * 80)
    print("Now Zendesk tickets can be properly assigned! 🎉")
    print("=" * 80 + "\n")


asyncio.run(fix_rules())
