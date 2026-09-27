#!/usr/bin/env python
"""
End-to-End Zendesk Flow Test

Creates a ticket and monitors the complete flow:
1. Create ticket in DB
2. Check processor processes it
3. Verify Zendesk is updated
4. Check database status
"""

import asyncio
import sys
import os
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from db.session import AsyncSessionLocal
from db.base import Ticket, TicketPrediction, RoutingDecision
from sqlalchemy.future import select
from sqlalchemy import desc
import uuid
import httpx


async def create_test_ticket():
    """Create a test ticket in the database"""
    print("\n" + "=" * 80)
    print("STEP 1: CREATE TEST TICKET")
    print("=" * 80)

    async with AsyncSessionLocal() as db:
        # Create a new ticket
        ticket_id = str(uuid.uuid4())
        zendesk_id = f"TEST-{int(datetime.now().timestamp())}"

        ticket = Ticket(
            id=ticket_id,
            zendesk_ticket_id=zendesk_id,
            subject="Payment processing issue - urgent",
            description="My payment failed and I need urgent help with billing",
            requester_name="Test User",
            requester_email="test@example.com",
            channel="api",
            status="received",
            raw_payload={"test": True},
        )

        db.add(ticket)
        await db.commit()
        await db.refresh(ticket)

        print(f"\n✅ Ticket created in DB")
        print(f"   Ticket ID (DB)     : {ticket_id}")
        print(f"   Ticket ID (Zendesk): {zendesk_id}")
        print(f"   Subject            : {ticket.subject}")
        print(f"   Status             : {ticket.status}")

        return ticket_id, zendesk_id


async def check_ticket_status(ticket_id, zendesk_id):
    """Check current status of ticket"""
    async with AsyncSessionLocal() as db:
        from sqlalchemy.orm import selectinload

        stmt = select(Ticket).where(Ticket.id == ticket_id).options(
            selectinload(Ticket.predictions),
            selectinload(Ticket.routing_decisions)
        )
        result = await db.execute(stmt)
        ticket = result.scalars().first()

        if not ticket:
            print(f"\n❌ Ticket not found in database!")
            return

        print(f"\n📊 Ticket Status in DB")
        print(f"   Status             : {ticket.status}")
        print(f"   Has Prediction     : {len(ticket.predictions) > 0}")
        print(f"   Has Routing        : {len(ticket.routing_decisions) > 0}")

        if ticket.routing_decisions:
            routing = ticket.routing_decisions[0]
            print(f"\n   Routing Decision:")
            print(f"     - Team          : {routing.assigned_team}")
            print(f"     - Group ID      : {routing.assigned_group_id}")
            print(f"     - Priority      : {routing.zendesk_priority}")
            print(f"     - Zendesk Updated: {routing.zendesk_updated}")
            print(f"     - Zendesk Error : {routing.zendesk_update_error or 'None'}")

        # Check Zendesk
        await check_zendesk_ticket(zendesk_id)


async def check_zendesk_ticket(zendesk_id):
    """Check ticket status in Zendesk"""
    from config.settings import settings

    print(f"\n🔗 Checking Zendesk Ticket {zendesk_id}")

    subdomain = settings.zendesk_subdomain
    email = settings.zendesk_email
    api_token = settings.zendesk_api_token
    base_url = f"https://{subdomain}.zendesk.com/api/v2"
    auth = (email, api_token)
    headers = {"Content-Type": "application/json"}

    try:
        async with httpx.AsyncClient() as client:
            response = await client.get(
                f"{base_url}/tickets/{zendesk_id}.json",
                auth=auth,
                headers=headers,
                timeout=30.0,
            )

            if response.status_code == 200:
                ticket_data = response.json()["ticket"]
                print(f"   ✅ Found in Zendesk")
                print(f"      Subject    : {ticket_data.get('subject')}")
                print(f"      Status     : {ticket_data.get('status')}")
                print(f"      Group ID   : {ticket_data.get('group_id') or 'UNASSIGNED'}")
                print(f"      Priority   : {ticket_data.get('priority')}")

                if ticket_data.get("group_id"):
                    print(f"\n   ✅ GROUP ASSIGNED IN ZENDESK")
                else:
                    print(f"\n   ❌ GROUP NOT ASSIGNED - still unassigned")

            else:
                print(f"   ❌ Not found in Zendesk (Status: {response.status_code})")

    except Exception as e:
        print(f"   ❌ Error checking Zendesk: {str(e)}")


async def wait_and_check(ticket_id, zendesk_id, wait_seconds=20):
    """Wait for processing and check status"""
    print(f"\n⏳ Waiting {wait_seconds} seconds for ticket processing...")

    for i in range(wait_seconds):
        print(f"   {i+1}/{wait_seconds}", end="\r")
        await asyncio.sleep(1)

    print("\n")
    await check_ticket_status(ticket_id, zendesk_id)


async def run_full_test():
    """Run the complete end-to-end test"""
    print("\n" + "█" * 80)
    print("█  END-TO-END ZENDESK FLOW TEST")
    print("█  Creates ticket and verifies complete routing -> Zendesk update flow")
    print("█" * 80)

    # Step 1: Create ticket
    ticket_id, zendesk_id = await create_test_ticket()

    # Step 2: Immediate check (before processing)
    print("\n" + "-" * 80)
    print("STEP 2: CHECK STATUS IMMEDIATELY (before processing)")
    print("-" * 80)
    await check_ticket_status(ticket_id, zendesk_id)

    # Step 3: Wait for processing
    print("\n" + "-" * 80)
    print("STEP 3: WAIT FOR WORKER PROCESSING")
    print("-" * 80)
    print("\n⚠️  IMPORTANT: Start the worker NOW if not running:")
    print("   cd backend && python -m worker.processor\n")

    await wait_and_check(ticket_id, zendesk_id, wait_seconds=25)

    # Step 4: Final verification
    print("\n" + "-" * 80)
    print("STEP 4: FINAL VERIFICATION")
    print("-" * 80)

    async with AsyncSessionLocal() as db:
        from sqlalchemy.orm import selectinload

        stmt = select(Ticket).where(Ticket.id == ticket_id).options(
            selectinload(Ticket.routing_decisions)
        )
        result = await db.execute(stmt)
        ticket = result.scalars().first()

        if not ticket or not ticket.routing_decisions:
            print("\n❌ ISSUE: No routing decision found!")
            print("   → Worker didn't process the ticket")
            print("   → Check if worker is running")
            print("   → Check worker logs for errors")
            return

        routing = ticket.routing_decisions[0]

        if routing.zendesk_updated:
            print("\n✅ SUCCESS: Zendesk was updated!")
            print(f"   Team: {routing.assigned_team}")
            print(f"   Group ID: {routing.assigned_group_id}")
            print(f"   Priority: {routing.zendesk_priority}")
        else:
            print("\n❌ ISSUE: Zendesk was NOT updated!")
            print(f"   Error: {routing.zendesk_update_error}")
            print("\n   Possible causes:")
            print("   1. Worker not running")
            print("   2. Worker crashed with exception")
            print("   3. Zendesk API call failed")
            print("   4. Zendesk credentials wrong")
            print("\n   Check worker logs for [ZENDESK UPDATE] messages")

    print("\n" + "█" * 80)
    print("█  TEST COMPLETE")
    print("█" * 80 + "\n")


if __name__ == "__main__":
    asyncio.run(run_full_test())
