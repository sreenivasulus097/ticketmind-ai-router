#!/usr/bin/env python
"""Check for duplicate human reviews"""

import asyncio
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from db.session import AsyncSessionLocal
from db.base import HumanReview, Ticket
from sqlalchemy.future import select
from sqlalchemy.orm import selectinload
from sqlalchemy import func


async def check_duplicates():
    print("\n" + "=" * 80)
    print("CHECKING FOR DUPLICATE HUMAN REVIEWS")
    print("=" * 80)

    async with AsyncSessionLocal() as db:
        # Check ticket 693FB5E7
        stmt = select(Ticket).where(Ticket.id == "693fb5e7").options(
            selectinload(Ticket.human_reviews)
        )
        result = await db.execute(stmt)
        ticket = result.scalars().first()

        if ticket:
            print(f"\n✓ Found Ticket: {ticket.id}")
            print(f"  Subject: {ticket.subject}")
            print(f"  Status: {ticket.status}")
            print(f"  Human Reviews Count: {len(ticket.human_reviews)}")

            if len(ticket.human_reviews) > 1:
                print(f"\n❌ ISSUE: {len(ticket.human_reviews)} review records for same ticket!")
                print("\nReview Details:")
                print("-" * 80)
                for i, review in enumerate(ticket.human_reviews, 1):
                    print(f"\nReview #{i}")
                    print(f"  ID: {review.id}")
                    print(f"  Status: {review.status}")
                    print(f"  Created: {review.created_at}")
                    print(f"  Reason: {review.reason_for_review[:50]}...")
            else:
                print(f"\n✓ Only 1 review record (correct)")
        else:
            print(f"❌ Ticket not found")

        # Check all tickets with duplicate reviews
        print(f"\n" + "=" * 80)
        print("ALL TICKETS WITH MULTIPLE REVIEWS")
        print("=" * 80)

        stmt = select(
            Ticket.id, Ticket.zendesk_ticket_id, func.count(HumanReview.id).label("review_count")
        ).join(HumanReview, Ticket.id == HumanReview.ticket_id, isouter=True).group_by(Ticket.id).having(
            func.count(HumanReview.id) > 1
        )

        result = await db.execute(stmt)
        duplicates = result.all()

        if duplicates:
            print(f"\nFound {len(duplicates)} tickets with multiple reviews:\n")
            print(f"{'Ticket ID':<38} {'Zendesk ID':<12} {'Review Count'}")
            print("-" * 80)
            for ticket_id, zendesk_id, count in duplicates:
                print(f"{str(ticket_id):<38} {str(zendesk_id):<12} {count}")
        else:
            print("\n✓ No duplicates found")


asyncio.run(check_duplicates())
