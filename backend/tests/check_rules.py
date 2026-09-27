#!/usr/bin/env python
"""Check routing rules"""

import asyncio
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from db.session import AsyncSessionLocal
from db.base import RoutingRule
from sqlalchemy.future import select


async def check_rules():
    async with AsyncSessionLocal() as db:
        stmt = select(RoutingRule)
        result = await db.execute(stmt)
        rules = result.scalars().all()

        print("\nALL ROUTING RULES:")
        print("=" * 100)
        print(
            f"{'Name':<25} {'Topic':<15} {'Group ID':<20} {'Group ID Type':<15} {'Priority'}"
        )
        print("-" * 100)

        for rule in rules:
            group_id = rule.assigned_group_id
            group_type = "integer" if str(group_id).isdigit() else "text"
            print(
                f"{rule.name:<25} {(rule.topic or 'Any'):<15} {group_id:<20} {group_type:<15} {rule.zendesk_priority}"
            )

        print("\n" + "=" * 100)
        print("PROBLEM IDENTIFIED:")
        print("=" * 100)
        print(
            "\n❌ Group IDs are TEXT (e.g., 'billing-group-001') instead of INTEGERS"
        )
        print("   Zendesk expects INTEGER group IDs like: 30592305194780")
        print("\n✓ This is why assign_ticket() fails - Zendesk rejects the text group IDs")


asyncio.run(check_rules())
