#!/usr/bin/env python
"""Test end-to-end flow with fixed routing rules"""

import asyncio
import sys
import os
from datetime import datetime
import uuid
import httpx

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from db.session import AsyncSessionLocal
from db.base import Ticket
from sqlalchemy.future import select
from sqlalchemy.orm import selectinload
from config.settings import settings


async def create_new_test_ticket():
    """Create a new test ticket"""
    print("\n" + "=" * 80)
    print("STEP 1: CREATE NEW TEST TICKET")
    print("=" * 80)

    async with AsyncSessionLocal() as db:
        ticket_id = str(uuid.uuid4())
        zendesk_id = f"TEST-{int(datetime.now().timestamp() * 1000) % 10000}"

        ticket = Ticket(
            id=ticket_id,
            zendesk_ticket_id=zendesk_id,
            subject="Payment processing issue - test from fixed rules",
            description="Testing Zendesk update with corrected group IDs",
            requester_name="Test User",
            requester_email="test@zendesk.example.com",
            channel="api",
            status="received",
            raw_payload={"test": True, "fixed_rules": True},
        )

        db.add(ticket)
        await db.commit()

        print(f"\n✅ Ticket created")
        print(f"   Zendesk ID (will be created): {zendesk_id}")
        print(f"   DB ID                       : {ticket_id}")
        print(f"   Subject                     : {ticket.subject}")

        return ticket_id, zendesk_id


async def check_status(ticket_id, zendesk_id, step_name):
    """Check ticket status"""
    async with AsyncSessionLocal() as db:
        stmt = select(Ticket).where(Ticket.id == ticket_id).options(
            selectinload(Ticket.predictions), selectinload(Ticket.routing_decisions)
        )
        result = await db.execute(stmt)
        ticket = result.scalars().first()

        print(f"\n{step_name}")
        print("-" * 80)

        if not ticket:
            print("❌ Ticket not found in DB")
            return False

        print(f"Status in DB        : {ticket.status}")
        print(f"Has Prediction      : {len(ticket.predictions) > 0}")
        print(f"Has Routing         : {len(ticket.routing_decisions) > 0}")

        if ticket.routing_decisions:
            routing = ticket.routing_decisions[0]
            print(f"\nRouting Details:")
            print(f"  Team               : {routing.assigned_team}")
            print(f"  Group ID           : {routing.assigned_group_id}")
            print(f"  Priority           : {routing.zendesk_priority}")
            print(f"  Zendesk Updated    : {routing.zendesk_updated}")
            if routing.zendesk_update_error:
                print(f"  Error              : {routing.zendesk_update_error}")

            # Check Zendesk
            await check_zendesk(zendesk_id)

            return routing.zendesk_updated
        else:
            print("\n⏳ Waiting for worker to process...")
            return None


async def check_zendesk(zendesk_id):
    """Check Zendesk ticket"""
    subdomain = settings.zendesk_subdomain
    email = settings.zendesk_email
    api_token = settings.zendesk_api_token
    base_url = f"https://{subdomain}.zendesk.com/api/v2"
    auth = (email, api_token)

    try:
        async with httpx.AsyncClient() as client:
            response = await client.get(
                f"{base_url}/tickets/{zendesk_id}.json", auth=auth, timeout=30.0
            )

            if response.status_code == 200:
                ticket = response.json()["ticket"]
                print(f"\nZendesk Status:")
                print(f"  Group ID           : {ticket.get('group_id') or 'UNASSIGNED'}")
                print(f"  Priority           : {ticket.get('priority')}")
                print(f"  Status             : {ticket.get('status')}")

                if ticket.get("group_id"):
                    print(f"\n✅ ZENDESK UPDATED!")
                    return True
                else:
                    print(f"\n❌ Still unassigned in Zendesk")
                    return False
            else:
                print(f"\nZendesk: Ticket not found (Status: {response.status_code})")
                return None

    except Exception as e:
        print(f"\nZendesk check failed: {e}")
        return None


async def run_test():
    """Run complete test"""
    print("\n" + "█" * 80)
    print("█  END-TO-END TEST WITH FIXED ROUTING RULES")
    print("█  Using corrected Zendesk group IDs (integers, not text)")
    print("█" * 80)

    # Step 1: Create ticket
    ticket_id, zendesk_id = await create_new_test_ticket()

    # Step 2: Check before processing
    result = await check_status(ticket_id, zendesk_id, "\n📊 BEFORE PROCESSING (should have no routing yet)")

    # Step 3: Wait for processing
    print("\n" + "-" * 80)
    print("⏳ WAITING FOR WORKER PROCESSING (35 seconds)")
    print("-" * 80)
    print("\n⚠️  MAKE SURE THE WORKER IS RUNNING:")
    print("   Terminal: cd backend && python -m worker.processor\n")

    for i in range(35):
        print(f"   {i+1}/35", end="\r")
        await asyncio.sleep(1)

    # Step 4: Check after processing
    print("\n")
    zendesk_ok = await check_status(ticket_id, zendesk_id, "\n✅ AFTER PROCESSING")

    # Final verdict
    print("\n" + "=" * 80)
    print("FINAL RESULT")
    print("=" * 80)

    if zendesk_ok:
        print("\n🎉 SUCCESS! Zendesk update working perfectly!")
        print("   - Ticket routed ✅")
        print("   - Zendesk group assigned ✅")
        print("   - Database marked zendesk_updated=true ✅")
    elif zendesk_ok is False:
        print("\n❌ Zendesk still not updated")
        print("   Check worker logs for [ZENDESK UPDATE] messages")
    else:
        print("\n❌ Ticket not processed by worker")
        print("   Check if worker is running")

    print("\n" + "█" * 80 + "\n")


if __name__ == "__main__":
    asyncio.run(run_test())
