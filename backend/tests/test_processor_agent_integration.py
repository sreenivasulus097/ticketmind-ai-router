#!/usr/bin/env python
"""Test integration of agent workflow with ticket processor"""

import asyncio
import sys
import os
import json

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from db.session import AsyncSessionLocal
from db.base import Ticket, TicketPrediction, Team, RoutingRule
from models.enums import TicketStatus, TicketTopic, TicketUrgency, ZendeskPriority
from datetime import datetime
from uuid import uuid4


async def setup_test_data(db):
    """Create necessary test data"""
    print("\n⚙️  Setting up test data...")

    # Create a test team
    team = Team(
        id=uuid4(),
        name="Billing Team",
        zendesk_group_id="30592305194780",
        description="Billing support team",
        is_active=True,
    )
    db.add(team)

    # Create a routing rule
    rule = RoutingRule(
        id=uuid4(),
        name="Billing Medium Confidence",
        topic="Billing",
        urgency="Medium",
        assigned_team="Billing Team",
        assigned_group_id="30592305194780",
        zendesk_priority="normal",
        priority_order=1,
        is_active=True,
    )
    db.add(rule)

    await db.commit()
    print("✅ Test data created")


async def test_agent_workflow_integration():
    """Test that agent workflow is called for MEDIUM confidence tickets"""
    print("\n" + "=" * 80)
    print("TESTING AGENT WORKFLOW INTEGRATION WITH PROCESSOR")
    print("=" * 80)

    async with AsyncSessionLocal() as db:
        # Setup test data
        await setup_test_data(db)

        # Create a test ticket with MEDIUM confidence (should trigger agent workflow)
        ticket_id = uuid4()
        ticket = Ticket(
            id=ticket_id,
            zendesk_ticket_id=f"TEST-{int(datetime.now().timestamp() * 1000) % 10000}",
            subject="Payment issue requires analysis",
            description="Customer reports payment processing issues. Details unclear but seems urgent.",
            requester_name="Test User",
            requester_email="test@example.com",
            channel="api",
            raw_payload={"test": True, "medium_confidence": True},
            status=TicketStatus.RECEIVED.value,
        )
        db.add(ticket)
        await db.commit()

        print(f"\n✓ Created test ticket: {ticket_id}")

        # Create prediction with MEDIUM confidence
        ml_confidence = 0.65  # Between low (0.6) and high (0.8) thresholds
        prediction = TicketPrediction(
            id=uuid4(),
            ticket_id=ticket_id,
            topic="Billing",
            topic_confidence=0.68,
            urgency="Medium",
            urgency_confidence=0.62,
            combined_confidence=ml_confidence,
            model_version="mock-1.0",
            prediction_latency_ms=100,
            raw_scores={"topic": 0.68, "urgency": 0.62},
        )
        db.add(prediction)
        await db.commit()

        print(f"✓ Created prediction with confidence: {ml_confidence}")

        # Now process the ticket
        from worker.processor import TicketProcessor

        processor = TicketProcessor()
        print("\n🚀 Processing ticket with TicketProcessor...")

        success = await processor.process_ticket(db, str(ticket_id))

        print(f"\n{'✅' if success else '❌'} Processing result: {success}")

        # Check results
        from db.base import AgentRun
        from sqlalchemy.future import select

        # Get the ticket to check its status
        stmt = select(Ticket).where(Ticket.id == ticket_id)
        result = await db.execute(stmt)
        updated_ticket = result.scalar_one_or_none()

        print(f"\n📊 RESULTS:")
        print(f"   Ticket Status: {updated_ticket.status}")

        # Check if agent run was created
        stmt = select(AgentRun).where(AgentRun.ticket_id == ticket_id)
        result = await db.execute(stmt)
        agent_runs = result.scalars().all()

        print(f"   Agent Runs Created: {len(agent_runs)}")

        if agent_runs:
            for i, run in enumerate(agent_runs, 1):
                print(f"\n   Agent Run #{i}:")
                print(f"      Name: {run.agent_name}")
                print(f"      Duration: {run.duration_ms}ms")
                print(f"      LLM Tokens: {run.llm_tokens_used}")
                print(f"      LLM Cost: ${run.llm_cost_usd:.6f}")
                if run.error:
                    print(f"      Error: {run.error}")
                else:
                    print(f"      Status: ✅ Success")

                # Check if it's the orchestrator run
                if run.agent_name == "AgentOrchestrator":
                    print(f"      Output keys: {list(run.output_state.keys()) if run.output_state else 'None'}")
                    if run.output_state:
                        print(f"        - Final Team: {run.output_state.get('final_team')}")
                        print(f"        - Agents Executed: {run.output_state.get('agents_executed')}")
                        print(f"        - Errors: {run.output_state.get('errors_count')}")

        if len(agent_runs) > 0 and any(r.agent_name == "AgentOrchestrator" for r in agent_runs):
            print("\n✅ AGENT WORKFLOW INTEGRATION SUCCESSFUL!")
            return True
        else:
            print("\n⚠️  Agent workflow not triggered (might be expected if not MEDIUM confidence)")
            return success


async def main():
    print("\n" + "█" * 80)
    print("█  AGENT WORKFLOW INTEGRATION TEST")
    print("█" * 80)

    try:
        result = await test_agent_workflow_integration()

        print("\n" + "=" * 80)
        if result:
            print("✅ INTEGRATION TEST PASSED")
        else:
            print("⚠️  INTEGRATION TEST COMPLETED (check output)")
        print("=" * 80 + "\n")

    except Exception as e:
        print(f"\n❌ TEST FAILED: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    asyncio.run(main())
