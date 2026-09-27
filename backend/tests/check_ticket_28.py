#!/usr/bin/env python
"""Check status of ticket 28"""

import asyncio
import sys
import os
import httpx

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from db.session import AsyncSessionLocal
from db.base import Ticket
from sqlalchemy.future import select
from sqlalchemy.orm import selectinload
from config.settings import settings


async def check():
    print("\n" + "=" * 80)
    print("CHECKING TICKET 28 - COMPLETE STATUS")
    print("=" * 80)

    # Check our database
    async with AsyncSessionLocal() as db:
        stmt = select(Ticket).where(Ticket.zendesk_ticket_id == "28").options(
            selectinload(Ticket.predictions), selectinload(Ticket.routing_decisions)
        )
        result = await db.execute(stmt)
        ticket = result.scalars().first()

        if ticket:
            print(f"\n✅ Found in our database")
            print(f"   DB ID               : {ticket.id}")
            print(f"   Zendesk ID          : {ticket.zendesk_ticket_id}")
            print(f"   Subject             : {ticket.subject}")
            print(f"   Status              : {ticket.status}")
            print(f"   Has Prediction      : {len(ticket.predictions) > 0}")
            print(f"   Has Routing         : {len(ticket.routing_decisions) > 0}")

            if ticket.predictions:
                pred = ticket.predictions[0]
                print(f"\n   PREDICTION:")
                print(f"     Topic       : {pred.topic}")
                print(f"     Urgency     : {pred.urgency}")
                print(f"     Confidence  : {pred.combined_confidence:.2%}")

            if ticket.routing_decisions:
                routing = ticket.routing_decisions[0]
                print(f"\n   ROUTING DECISION:")
                print(f"     Team        : {routing.assigned_team}")
                print(f"     Group ID    : {routing.assigned_group_id}")
                print(f"     Priority    : {routing.zendesk_priority}")
                print(f"     Zendesk Updated : {routing.zendesk_updated}")
                if routing.zendesk_update_error:
                    print(f"     Error       : {routing.zendesk_update_error}")
                else:
                    print(f"     Error       : None")
        else:
            print(f"❌ Not found in our database")

    # Check Zendesk
    print(f"\n" + "-" * 80)
    print(f"ZENDESK STATUS (Live)")
    print(f"-" * 80)

    subdomain = settings.zendesk_subdomain
    email = settings.zendesk_email
    api_token = settings.zendesk_api_token
    base_url = f"https://{subdomain}.zendesk.com/api/v2"
    auth = (email, api_token)

    async with httpx.AsyncClient() as client:
        response = await client.get(
            f"{base_url}/tickets/28.json", auth=auth, timeout=30.0
        )

        if response.status_code == 200:
            ticket_data = response.json()["ticket"]
            print(f"\n✅ Found in Zendesk")
            print(f"   Zendesk ID   : {ticket_data['id']}")
            print(f"   Subject      : {ticket_data['subject']}")
            print(f"   Status       : {ticket_data['status']}")
            group_id = ticket_data.get("group_id")
            print(f"   Group ID     : {group_id or 'UNASSIGNED'}")
            print(f"   Priority     : {ticket_data['priority']}")

            if group_id:
                print(f"\n✅ GROUP IS ASSIGNED IN ZENDESK")
            else:
                print(f"\n❌ STILL UNASSIGNED IN ZENDESK")

    print("\n" + "=" * 80)


asyncio.run(check())
