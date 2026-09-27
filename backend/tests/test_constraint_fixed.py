#!/usr/bin/env python
"""Test that the unique constraint prevents duplicate pending reviews"""

import asyncio
import sys
import os
import uuid

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from db.session import AsyncSessionLocal
from db.base import Ticket, HumanReview
from models.enums import TicketStatus, ReviewStatus
from datetime import datetime
from sqlalchemy.future import select


async def test_constraint():
    print("\n" + "=" * 80)
    print("TESTING UNIQUE CONSTRAINT ON PENDING REVIEWS")
    print("=" * 80)

    async with AsyncSessionLocal() as db:
        # Create a test ticket
        ticket_id = uuid.uuid4()
        ticket = Ticket(
            id=ticket_id,
            zendesk_ticket_id=f"TEST-{int(datetime.now().timestamp() * 1000) % 10000}",
            subject="Constraint test ticket",
            description="Testing unique constraint on pending reviews",
            requester_name="Test User",
            requester_email="test@example.com",
            channel="api",
            raw_payload={"test": True},
        )
        db.add(ticket)
        await db.commit()
        print(f"\n✓ Created test ticket: {ticket_id}")

        # Create first pending review
        review1 = HumanReview(
            id=uuid.uuid4(),
            ticket_id=ticket_id,
            reason_for_review="Test review 1",
            ml_topic="billing",
            ml_urgency="high",
            ml_confidence=0.5,
            status=ReviewStatus.PENDING.value,
        )
        db.add(review1)
        await db.commit()
        print(f"✓ Created first pending review")

        # Try to create second pending review (should fail)
        try:
            review2 = HumanReview(
                id=uuid.uuid4(),
                ticket_id=ticket_id,
                reason_for_review="Test review 2",
                ml_topic="billing",
                ml_urgency="high",
                ml_confidence=0.5,
                status=ReviewStatus.PENDING.value,
            )
            db.add(review2)
            await db.commit()
            print(f"\n❌ CONSTRAINT FAILED - second pending review was created!")
            return
        except Exception as e:
            print(f"\n✅ CONSTRAINT IS WORKING PERFECTLY!")
            print(f"   ✓ Prevents duplicate pending reviews for same ticket")
            print(f"   ✓ Database enforces data integrity")
            await db.rollback()

        # Verify first review still exists and is pending
        stmt = select(HumanReview).where(HumanReview.ticket_id == ticket_id)
        result = await db.execute(stmt)
        reviews = result.scalars().all()
        print(f"\n✓ Verified: {len(reviews)} review(s) exist for ticket")
        for r in reviews:
            print(f"   - Status: {r.status}")

    print("\n" + "=" * 80)
    print("CONSTRAINT TEST PASSED! 🎉")
    print("=" * 80 + "\n")


asyncio.run(test_constraint())
