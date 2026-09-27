#!/usr/bin/env python
"""Simple integration test for agent workflow with processor"""

import asyncio
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from worker.processor import TicketProcessor
from providers.llm.mock import MockLLMProvider
from agents.orchestrator import AgentOrchestrator


async def test_agent_orchestrator_directly():
    """Test the agent orchestrator directly"""
    print("\n" + "=" * 80)
    print("DIRECT AGENT ORCHESTRATOR TEST")
    print("=" * 80)

    from db.session import AsyncSessionLocal

    async with AsyncSessionLocal() as db:
        llm = MockLLMProvider()
        orchestrator = AgentOrchestrator(llm, db)

        # Create test state
        from agents.state import AgentState

        test_state: AgentState = {
            "ticket_id": "test-integration-001",
            "ticket_subject": "Account access issues",
            "ticket_description": "Cannot access my account for 2 days now. Urgent!",
            "ticket_requester_email": "user@example.com",
            "ticket_channel": "email",
            "ml_topic": "Account",
            "ml_urgency": "High",
            "ml_topic_confidence": 0.72,
            "ml_urgency_confidence": 0.65,
            "ml_combined_confidence": 0.685,
            "confidence_level": "medium",
            "ticket_analysis": None,
            "topic_analysis": None,
            "urgency_analysis": None,
            "policy_context": None,
            "routing_proposal": None,
            "validation_result": None,
            "final_topic": None,
            "final_urgency": None,
            "final_team": None,
            "final_group_id": None,
            "final_priority": None,
            "final_confidence": None,
            "final_reason": None,
            "needs_human_review": False,
            "human_review_reason": None,
            "agent_trace": [],
            "errors": [],
            "llm_tokens_total": 0,
            "llm_cost_total_usd": 0.0,
        }

        print("\n🚀 Running agent workflow...")
        state = await orchestrator.run_workflow(test_state)

        print("\n✅ WORKFLOW COMPLETED")
        print(f"   Final Topic: {state['final_topic']}")
        print(f"   Final Urgency: {state['final_urgency']}")
        print(f"   Final Team: {state['final_team']}")
        print(f"   Agents Executed: {len(state['agent_trace'])}")
        print(f"   LLM Tokens: {state['llm_tokens_total']}")
        print(f"   LLM Cost: ${state['llm_cost_total_usd']:.6f}")
        print(f"   Errors: {len(state['errors'])}")

        return state['final_team'] is not None


async def test_processor_llm_integration():
    """Test that processor initializes LLM correctly"""
    print("\n" + "=" * 80)
    print("PROCESSOR LLM INITIALIZATION TEST")
    print("=" * 80)

    print("\n🔧 Initializing TicketProcessor...")
    processor = TicketProcessor()

    print(f"   LLM Provider: {processor.llm_provider.__class__.__name__}")
    print(f"   Queue Provider: {processor.queue_provider.__class__.__name__}")
    print(f"   Ticketing Provider: {processor.ticketing_provider.__class__.__name__}")

    # Test LLM can make calls
    print("\n🧪 Testing LLM provider...")
    response = await processor.llm_provider.complete(
        system_prompt="Test system prompt",
        user_prompt="Test user prompt"
    )

    print(f"   Response length: {len(response.content)} chars")
    print(f"   Tokens used: {response.tokens_used}")
    print(f"   Cost: ${response.cost_usd:.6f}")

    return response.content is not None and len(response.content) > 0


async def main():
    print("\n" + "█" * 80)
    print("█  AGENT WORKFLOW & PROCESSOR INTEGRATION TESTS")
    print("█" * 80)

    try:
        result1 = await test_processor_llm_integration()
        result2 = await test_agent_orchestrator_directly()

        print("\n" + "=" * 80)
        print("TEST SUMMARY")
        print("=" * 80)
        print(f"Processor LLM Initialization: {'✅ PASSED' if result1 else '❌ FAILED'}")
        print(f"Agent Orchestrator Workflow: {'✅ PASSED' if result2 else '❌ FAILED'}")

        if result1 and result2:
            print("\n🎉 ALL INTEGRATION TESTS PASSED!")

        print("=" * 80 + "\n")

    except Exception as e:
        print(f"\n❌ ERROR: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    asyncio.run(main())
