#!/usr/bin/env python
"""Fix duplicate human review records"""

import asyncio
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from db.session import AsyncSessionLocal
from db.base import Ticket, HumanReview
from sqlalchemy.future import select
from sqlalchemy.orm import selectinload
from sqlalchemy import func, cast, String


async def fix_duplicates():
    print("\n" + "=" * 80)
    print("FIXING DUPLICATE HUMAN REVIEWS")
    print("=" * 80)

    ticket_id = "693fb5e7-ea54-4a62-ad0a-23aff855f227"

    async with AsyncSessionLocal() as db:
        # Get all reviews for this ticket
        stmt = select(Ticket).where(Ticket.id == ticket_id).options(
            selectinload(Ticket.human_reviews)
        )
        result = await db.execute(stmt)
        ticket = result.scalars().first()

        if not ticket:
            print(f"❌ Ticket not found: {ticket_id}")
            return

        print(f"\n✓ Found Ticket: {ticket.id}")
        print(f"  Subject: {ticket.subject}")
        print(f"  Total Reviews: {len(ticket.human_reviews)}")

        if len(ticket.human_reviews) > 1:
            # Sort by created_at to keep oldest, delete others
            reviews_sorted = sorted(ticket.human_reviews, key=lambda r: r.created_at)
            keep_review = reviews_sorted[0]
            delete_reviews = reviews_sorted[1:]

            print(f"\n❌ ISSUE: {len(ticket.human_reviews)} duplicate reviews found!")
            print(f"\nWill keep review (oldest):")
            print(f"  ID: {keep_review.id}")
            print(f"  Created: {keep_review.created_at}")
            print(f"  Status: {keep_review.status}")

            print(f"\nWill delete {len(delete_reviews)} duplicate reviews:")
            review_ids_to_delete = []
            for i, review in enumerate(delete_reviews, 1):
                print(f"  {i}. ID: {review.id} | Created: {review.created_at}")
                review_ids_to_delete.append(review.id)

            # Delete duplicates using direct delete statement
            from sqlalchemy import delete as sql_delete
            delete_stmt = sql_delete(HumanReview).where(
                HumanReview.id.in_(review_ids_to_delete)
            )
            result = await db.execute(delete_stmt)
            await db.commit()

            print(f"\n✅ Deleted {len(delete_reviews)} duplicate reviews!")

            # Verify fix
            stmt = select(Ticket).where(Ticket.id == ticket_id).options(
                selectinload(Ticket.human_reviews)
            )
            result = await db.execute(stmt)
            ticket = result.scalars().first()

            print(f"\n✓ Verification:")
            print(f"  Reviews now: {len(ticket.human_reviews)}")
            if len(ticket.human_reviews) == 1:
                print(f"  ✅ FIXED!")
            else:
                print(f"  ❌ Still has duplicates")
        else:
            print(f"\n✓ Only 1 review (correct - no action needed)")

    # Check if there are other tickets with duplicates
    print(f"\n" + "=" * 80)
    print("SCANNING FOR OTHER DUPLICATE REVIEWS")
    print("=" * 80)

    async with AsyncSessionLocal() as db:
        stmt = select(
            Ticket.id, Ticket.subject, func.count(HumanReview.id).label("review_count")
        ).join(HumanReview, Ticket.id == HumanReview.ticket_id, isouter=True).group_by(
            Ticket.id, Ticket.subject
        ).having(func.count(HumanReview.id) > 1).order_by(func.count(HumanReview.id).desc())

        result = await db.execute(stmt)
        duplicates = result.all()

        if duplicates:
            print(f"\n❌ Found {len(duplicates)} other tickets with multiple reviews:\n")
            for ticket_id, subject, count in duplicates:
                print(f"  {str(ticket_id):<40} {count} reviews")
            print(f"\nRun this script again to fix the next ticket")
        else:
            print(f"\n✅ No other duplicate reviews found!")

    print("\n" + "=" * 80 + "\n")


asyncio.run(fix_duplicates())
