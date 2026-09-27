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
        print(f"✓ Created first pending review: {review1.id}")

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
        except Exception as e:
            print(f"\n✅ CONSTRAINT WORKING!")
            print(f"   Error (expected): {type(e).__name__}")
            print(f"   Message: {str(e)[:100]}...")

        # Verify first review still exists
        from sqlalchemy.future import select
        stmt = select(HumanReview).where(HumanReview.ticket_id == ticket_id)
        result = await db.execute(stmt)
        reviews = result.scalars().all()
        print(f"\n✓ Pending reviews for ticket: {len(reviews)}")

        # Now approve the first review and create a second pending review
        await db.rollback()
        stmt = select(HumanReview).where(HumanReview.id == review1.id)
        result = await db.execute(stmt)
        existing_review = result.scalar_one_or_none()
        if existing_review:
            existing_review.status = ReviewStatus.APPROVED.value
            await db.commit()
            print(f"\n✓ Approved first review")

            # Now try to create a new pending review (should succeed)
            try:
                review3 = HumanReview(
                    id=uuid.uuid4(),
                    ticket_id=ticket_id,
                    reason_for_review="Test review 3",
                    ml_topic="billing",
                    ml_urgency="high",
                    ml_confidence=0.5,
                    status=ReviewStatus.PENDING.value,
                )
                db.add(review3)
                await db.commit()
                print(f"✓ Created new pending review after approving first one")
                print(f"✅ CONSTRAINT ALLOWS MULTIPLE REVIEWS IF NOT ALL PENDING")
            except Exception as e:
                print(f"❌ CONSTRAINT TOO STRICT: {str(e)}")

    print("\n" + "=" * 80 + "\n")


asyncio.run(test_constraint())
