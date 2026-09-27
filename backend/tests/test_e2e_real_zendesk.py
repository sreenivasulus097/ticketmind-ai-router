#!/usr/bin/env python
"""
End-to-End Test with REAL Zendesk Ticket

Uses an actual unassigned ticket from Zendesk and processes it through our system.
"""

import asyncio
import sys
import os
from datetime import datetime
import uuid

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from db.session import AsyncSessionLocal
from db.base import Ticket
from sqlalchemy.future import select
from sqlalchemy.orm import selectinload


async def create_ticket_in_our_db(zendesk_id, subject):
    """Add a real Zendesk ticket to our database"""
    print("\n" + "=" * 80)
    print("STEP 1: ADD ZENDESK TICKET TO OUR DATABASE")
    print("=" * 80)

    async with AsyncSessionLocal() as db:
        ticket_id = str(uuid.uuid4())

        ticket = Ticket(
            id=ticket_id,
            zendesk_ticket_id=str(zendesk_id),
            subject=subject,
            description=f"Ticket {zendesk_id} from Zendesk - auto-routed through TicketMind",
            requester_name="Test User",
            requester_email="test@example.com",
            channel="system",
            status="received",
            raw_payload={"zendesk_id": zendesk_id, "auto_created": True},
        )

        db.add(ticket)
        await db.commit()

        print(f"\n✅ Ticket added to our database")
        print(f"   Ticket ID (Zendesk)  : {zendesk_id}")
        print(f"   Ticket ID (Our DB)   : {ticket_id}")
        print(f"   Subject              : {subject}")

        return ticket_id, zendesk_id


async def check_status_detailed(ticket_id, zendesk_id):
    """Check detailed status"""
    async with AsyncSessionLocal() as db:
        stmt = select(Ticket).where(Ticket.id == ticket_id).options(
            selectinload(Ticket.predictions), selectinload(Ticket.routing_decisions)
        )
        result = await db.execute(stmt)
        ticket = result.scalars().first()

        if not ticket:
            print(f"❌ Ticket not found in DB!")
            return False

        print(f"\n📊 TICKET STATUS IN OUR DATABASE")
        print(f"   Status               : {ticket.status}")
        print(f"   Has ML Prediction    : {len(ticket.predictions) > 0}")
        print(f"   Has Routing Decision : {len(ticket.routing_decisions) > 0}")

        if ticket.routing_decisions:
            routing = ticket.routing_decisions[0]
            print(f"\n   ROUTING DECISION:")
            print(f"     ✓ Assigned Team     : {routing.assigned_team}")
            print(f"     ✓ Group ID          : {routing.assigned_group_id}")
            print(f"     ✓ Priority          : {routing.zendesk_priority}")
            print(f"     ✓ Zendesk Updated   : {routing.zendesk_updated}")
            if routing.zendesk_update_error:
                print(f"     ✗ Error             : {routing.zendesk_update_error}")

            return routing.zendesk_updated
        else:
            print(f"\n   ❌ NO ROUTING DECISION YET")
            print(f"   → Worker hasn't processed this ticket")
            return False


async def check_zendesk_ui(zendesk_id):
    """Check ticket in Zendesk UI"""
    import httpx
    from config.settings import settings

    print(f"\n🔗 CHECKING ZENDESK UI")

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
                ticket_data = response.json()["ticket"]
                print(f"   ✓ Ticket found in Zendesk")
                print(f"     Subject    : {ticket_data.get('subject')}")
                print(f"     Status     : {ticket_data.get('status')}")
                print(f"     Group ID   : {ticket_data.get('group_id') or 'UNASSIGNED'}")
                print(f"     Priority   : {ticket_data.get('priority')}")

                if ticket_data.get("group_id"):
                    print(f"\n   ✅ GROUP ASSIGNED IN ZENDESK!")
                    return True
                else:
                    print(f"\n   ❌ STILL UNASSIGNED IN ZENDESK")
                    return False
            else:
                print(f"   ❌ Error: {response.status_code}")
                return False

    except Exception as e:
        print(f"   ❌ Exception: {str(e)}")
        return False


async def run_test():
    """Run complete E2E test"""
    print("\n" + "█" * 80)
    print("█  END-TO-END TEST WITH REAL ZENDESK TICKET")
    print("█  Using actual unassigned ticket ID 28")
    print("█" * 80)

    # Use the unassigned ticket
    ZENDESK_ID = 28
    SUBJECT = "Charged twice for same transaction"

    # Step 1: Add to our DB
    ticket_id, zendesk_id = await create_ticket_in_our_db(ZENDESK_ID, SUBJECT)

    # Step 2: Immediate check
    print("\n" + "-" * 80)
    print("STEP 2: CHECK BEFORE PROCESSING")
    print("-" * 80)
    await check_status_detailed(ticket_id, zendesk_id)
    await check_zendesk_ui(zendesk_id)

    # Step 3: Wait for processing
    print("\n" + "-" * 80)
    print("STEP 3: WAITING FOR WORKER PROCESSING (30 seconds)")
    print("-" * 80)
    print(
        "\n⚠️  MAKE SURE THE WORKER IS RUNNING:"
    )
    print("   cd backend && python -m worker.processor\n")

    for i in range(30):
        print(f"   Waiting... {i+1}/30", end="\r")
        await asyncio.sleep(1)

    # Step 4: Check after processing
    print("\n\n" + "-" * 80)
    print("STEP 4: CHECK AFTER PROCESSING")
    print("-" * 80)
    db_updated = await check_status_detailed(ticket_id, zendesk_id)
    zendesk_updated = await check_zendesk_ui(zendesk_id)

    # Step 5: Final verdict
    print("\n" + "=" * 80)
    print("FINAL RESULT")
    print("=" * 80)

    if db_updated and zendesk_updated:
        print("\n✅ SUCCESS! End-to-end flow working perfectly!")
        print("   - Ticket routed in our system ✅")
        print("   - Zendesk updated with group ✅")
        print("   - Database marked zendesk_updated=true ✅")
    elif db_updated and not zendesk_updated:
        print("\n⚠️  PARTIAL SUCCESS")
        print("   - Ticket routed in our system ✅")
        print("   - But Zendesk NOT updated ❌")
        print("   - Check worker logs for [ZENDESK UPDATE] errors")
    else:
        print("\n❌ FAILURE - Ticket not processed")
        print("   - Check if worker is running")
        print("   - Check worker logs for errors")
        print("   - Check database for exceptions")

    print("\n" + "█" * 80 + "\n")


if __name__ == "__main__":
    asyncio.run(run_test())
