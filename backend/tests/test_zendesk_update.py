#!/usr/bin/env python
"""
Standalone Zendesk API Test Script

Tests:
1. Authentication with Zendesk
2. Getting a ticket
3. Assigning a ticket to a group
4. Adding internal notes

Run with: python tests/test_zendesk_update.py
"""

import asyncio
import httpx
import sys
import os
from datetime import datetime

# Load environment variables
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from config.settings import settings


async def test_zendesk():
    """Run all Zendesk tests"""
    print("\n" + "=" * 80)
    print("ZENDESK API TEST SUITE")
    print("=" * 80)

    subdomain = settings.zendesk_subdomain
    email = settings.zendesk_email
    api_token = settings.zendesk_api_token
    base_url = f"https://{subdomain}.zendesk.com/api/v2"
    auth = (email, api_token)
    headers = {"Content-Type": "application/json"}

    # Validation
    if not subdomain:
        print("\n❌ ZENDESK_SUBDOMAIN not configured")
        return
    if not email:
        print("\n❌ ZENDESK_EMAIL not configured")
        return
    if not api_token:
        print("\n❌ ZENDESK_API_TOKEN not configured")
        return

    print(f"\nSubdomain: {subdomain}")
    print(f"Email    : {email}")
    print(f"Base URL : {base_url}")

    async with httpx.AsyncClient() as client:
        # TEST 1: Authentication
        print("\n" + "-" * 80)
        print("TEST 1: Authentication")
        print("-" * 80)

        try:
            response = await client.get(
                f"{base_url}/users/me.json",
                auth=auth,
                headers=headers,
                timeout=30.0
            )

            if response.status_code == 200:
                user_data = response.json()["user"]
                print(f"✅ Auth works!")
                print(f"   Authenticated as: {user_data.get('name')} ({user_data.get('email')})")
                print(f"   User ID: {user_data.get('id')}")
            else:
                print(f"❌ Auth failed!")
                print(f"   Status: {response.status_code}")
                print(f"   Response: {response.text}")
                return

        except Exception as e:
            print(f"❌ Auth exception: {str(e)}")
            return

        # TEST 2: Get latest ticket
        print("\n" + "-" * 80)
        print("TEST 2: Get Latest Ticket from our Database")
        print("-" * 80)

        # Query our database for the latest ticket
        try:
            from db.session import AsyncSessionLocal
            from db.base import Ticket
            from sqlalchemy.future import select
            from sqlalchemy import desc

            async with AsyncSessionLocal() as db:
                stmt = select(Ticket).order_by(desc(Ticket.created_at)).limit(1)
                result = await db.execute(stmt)
                ticket = result.scalars().first()

                if not ticket:
                    print("❌ No tickets in database")
                    return

                zendesk_id = ticket.zendesk_ticket_id
                print(f"✅ Found ticket in DB: {zendesk_id}")
                print(f"   Subject: {ticket.subject}")
                print(f"   Status: {ticket.status}")

        except Exception as e:
            print(f"❌ Database query failed: {str(e)}")
            return

        # TEST 3: Fetch ticket from Zendesk
        print("\n" + "-" * 80)
        print("TEST 3: Fetch Ticket from Zendesk")
        print("-" * 80)

        try:
            response = await client.get(
                f"{base_url}/tickets/{zendesk_id}.json",
                auth=auth,
                headers=headers,
                timeout=30.0
            )

            if response.status_code == 200:
                ticket_data = response.json()["ticket"]
                print(f"✅ Fetched ticket {zendesk_id}!")
                print(f"   Subject    : {ticket_data.get('subject')}")
                print(f"   Status     : {ticket_data.get('status')}")
                print(f"   Group ID   : {ticket_data.get('group_id')}")
                print(f"   Priority   : {ticket_data.get('priority')}")
            else:
                print(f"❌ Failed to fetch ticket!")
                print(f"   Status: {response.status_code}")
                print(f"   Response: {response.text}")
                return

        except Exception as e:
            print(f"❌ Fetch exception: {str(e)}")
            return

        # TEST 4: Update ticket group
        print("\n" + "-" * 80)
        print("TEST 4: Update Ticket Group")
        print("-" * 80)

        billing_group_id = settings.zendesk_billing_group_id
        if not billing_group_id:
            print("⚠️  ZENDESK_BILLING_GROUP_ID not configured, skipping update test")
        else:
            try:
                payload = {
                    "ticket": {
                        "group_id": int(billing_group_id),
                        "priority": "high",
                        "status": "open"
                    }
                }

                print(f"Updating with group_id={billing_group_id}, priority=high")

                response = await client.put(
                    f"{base_url}/tickets/{zendesk_id}.json",
                    json=payload,
                    auth=auth,
                    headers=headers,
                    timeout=30.0
                )

                if response.status_code == 200:
                    updated = response.json()["ticket"]
                    print(f"✅ Update successful!")
                    print(f"   New Group ID : {updated.get('group_id')}")
                    print(f"   New Priority : {updated.get('priority')}")
                    print(f"   New Status   : {updated.get('status')}")
                else:
                    print(f"❌ Update failed!")
                    print(f"   Status: {response.status_code}")
                    print(f"   Response: {response.text}")

            except Exception as e:
                print(f"❌ Update exception: {str(e)}")

        # TEST 5: Add internal comment
        print("\n" + "-" * 80)
        print("TEST 5: Add Internal Comment")
        print("-" * 80)

        try:
            payload = {
                "ticket": {
                    "comment": {
                        "body": f"[TEST] Internal note added at {datetime.now().isoformat()}",
                        "public": False
                    }
                }
            }

            response = await client.put(
                f"{base_url}/tickets/{zendesk_id}.json",
                json=payload,
                auth=auth,
                headers=headers,
                timeout=30.0
            )

            if response.status_code == 200:
                print(f"✅ Comment added successfully!")
            else:
                print(f"❌ Failed to add comment!")
                print(f"   Status: {response.status_code}")
                print(f"   Response: {response.text}")

        except Exception as e:
            print(f"❌ Comment exception: {str(e)}")

    print("\n" + "=" * 80)
    print("TEST SUITE COMPLETE")
    print("=" * 80 + "\n")


if __name__ == "__main__":
    asyncio.run(test_zendesk())
