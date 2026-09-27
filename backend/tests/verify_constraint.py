#!/usr/bin/env python
"""Verify the unique constraint was created"""

import asyncio
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from db.session import AsyncSessionLocal
from sqlalchemy import text


async def verify_constraint():
    print("\n" + "=" * 80)
    print("VERIFYING UNIQUE CONSTRAINT ON PENDING REVIEWS")
    print("=" * 80)

    async with AsyncSessionLocal() as db:
        # Check if the index exists
        query = text("""
            SELECT indexname, indexdef
            FROM pg_indexes
            WHERE tablename = 'human_reviews'
            AND indexname = 'idx_human_review_pending_ticket'
        """)

        result = await db.execute(query)
        row = result.first()

        if row:
            print(f"\n✅ CONSTRAINT FOUND!")
            print(f"   Index Name: {row[0]}")
            print(f"   Definition: {row[1]}")
        else:
            print(f"\n❌ CONSTRAINT NOT FOUND")
            print("   Available indexes on human_reviews:")

            query = text("""
                SELECT indexname, indexdef
                FROM pg_indexes
                WHERE tablename = 'human_reviews'
                ORDER BY indexname
            """)
            result = await db.execute(query)
            for row in result.all():
                print(f"     - {row[0]}: {row[1]}")


asyncio.run(verify_constraint())
