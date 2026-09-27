#!/usr/bin/env python
"""List recent Zendesk tickets"""

import asyncio
import httpx
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from config.settings import settings


async def get_zendesk_tickets():
    subdomain = settings.zendesk_subdomain
    email = settings.zendesk_email
    api_token = settings.zendesk_api_token
    base_url = f"https://{subdomain}.zendesk.com/api/v2"
    auth = (email, api_token)

    async with httpx.AsyncClient() as client:
        # Get recent unassigned tickets
        response = await client.get(
            f"{base_url}/tickets.json?per_page=10&sort_by=created_at&sort_order=desc",
            auth=auth,
            timeout=30.0,
        )

        if response.status_code == 200:
            tickets = response.json()["tickets"]
            print("\nRecent Zendesk Tickets:")
            print("=" * 100)
            print(f"{'ID':<8} {'Subject':<45} {'Group':<20} {'Priority':<10} {'Status'}")
            print("-" * 100)

            for ticket in tickets[:15]:
                group = ticket.get("group_id") or "Unassigned"
                subject = ticket["subject"][:44]
                print(
                    f"{ticket['id']:<8} {subject:<45} {str(group):<20} "
                    f"{ticket.get('priority', 'normal'):<10} {ticket['status']}"
                )

            # Show unassigned tickets
            print("\n" + "=" * 100)
            print("RECOMMENDED: Use an UNASSIGNED ticket for testing (Group = Unassigned)")
            print("=" * 100)


asyncio.run(get_zendesk_tickets())
