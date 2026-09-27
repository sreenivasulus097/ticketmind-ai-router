#!/usr/bin/env python
"""Find ticket by partial ID"""

import asyncio
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from db.session import AsyncSessionLocal
from db.base import Ticket, HumanReview
from sqlalchemy.future import select
from sqlalchemy.orm import selectinload
from sqlalchemy import func, cast, String


async def find_ticket():
    partial_id = "693FB5E7"

    async with AsyncSessionLocal() as db:
        # Search by partial ID (cast UUID to text)
        stmt = select(Ticket).where(
            cast(Ticket.id, String).ilike(f"%{partial_id}%")
        ).options(selectinload(Ticket.human_reviews))

        result = await db.execute(stmt)
        tickets = result.scalars().all()

        if tickets:
            for ticket in tickets:
                print(f"\n✓ Found Ticket")
                print(f"  Full ID: {ticket.id}")
                print(f"  Subject: {ticket.subject}")
                print(f"  Reviews Count: {len(ticket.human_reviews)}")
        else:
            print(f"❌ No tickets found matching {partial_id}")

            # Try searching all tickets for ones with multiple reviews
            print("\n" + "=" * 80)
            print("TICKETS WITH DUPLICATE REVIEWS")
            print("=" * 80)

            stmt = select(
                Ticket.id, Ticket.subject, func.count(HumanReview.id).label("review_count")
            ).join(HumanReview, Ticket.id == HumanReview.ticket_id, isouter=True).group_by(
                Ticket.id, Ticket.subject
            ).having(func.count(HumanReview.id) > 1).order_by(func.count(HumanReview.id).desc())

            result = await db.execute(stmt)
            duplicates = result.all()

            if duplicates:
                print(f"\nFound {len(duplicates)} tickets with multiple reviews:\n")
                print(f"{'Ticket ID':<40} {'Review Count':<15} {'Subject'}")
                print("-" * 80)
                for ticket_id, subject, count in duplicates:
                    print(f"{str(ticket_id):<40} {count:<15} {subject[:40]}")
            else:
                print("\n✓ No duplicates found")


asyncio.run(find_ticket())
