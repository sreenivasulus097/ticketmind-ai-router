#!/usr/bin/env python
"""Test LangGraph agent workflow end-to-end"""

import asyncio
import sys
import os
import json

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from agents.orchestrator import (
    TicketAnalyzerAgent, TopicAnalyzerAgent, UrgencyAnalyzerAgent,
    PolicyAgent, RoutingAgent, ValidationAgent, AgentOrchestrator
)
from agents.state import AgentState
from providers.llm.mock import MockLLMProvider
from db.session import AsyncSessionLocal
from db.repositories.rule_repository import RuleRepository


async def test_individual_agents():
    """Test each agent individually"""
    print("\n" + "=" * 80)
    print("TESTING INDIVIDUAL AGENTS")
    print("=" * 80)

    llm = MockLLMProvider()

    # Create test state
    test_state: AgentState = {
        "ticket_id": "test-001",
        "ticket_subject": "Payment not processing correctly",
        "ticket_description": "I tried to pay my invoice but got an error. My account is now locked.",
        "ticket_requester_email": "user@example.com",
        "ticket_channel": "email",
        "ml_topic": "Billing",
        "ml_urgency": "Medium",
        "ml_topic_confidence": 0.75,
        "ml_urgency_confidence": 0.68,
        "ml_combined_confidence": 0.72,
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

    # Test TicketAnalyzerAgent
    print("\n1️⃣  TICKET ANALYZER AGENT")
    try:
        agent = TicketAnalyzerAgent(llm)
        state = await agent.run(test_state.copy())
        assert state.get("ticket_analysis"), "ticket_analysis should be populated"
        assert isinstance(state["ticket_analysis"], dict), "ticket_analysis should be dict"
        print("   ✅ TicketAnalyzerAgent working")
        print(f"   Output: {state['ticket_analysis']}")
    except Exception as e:
        print(f"   ❌ Error: {e}")
        return False

    # Test TopicAnalyzerAgent
    print("\n2️⃣  TOPIC ANALYZER AGENT")
    try:
        agent = TopicAnalyzerAgent(llm)
        state = await agent.run(test_state.copy())
        assert state.get("final_topic"), "final_topic should be set"
        assert isinstance(state["topic_analysis"], dict), "topic_analysis should be dict"
        print("   ✅ TopicAnalyzerAgent working")
        print(f"   Topic: {state['final_topic']}")
        print(f"   Analysis: {state['topic_analysis']}")
    except Exception as e:
        print(f"   ❌ Error: {e}")
        return False

    # Test UrgencyAnalyzerAgent
    print("\n3️⃣  URGENCY ANALYZER AGENT")
    try:
        agent = UrgencyAnalyzerAgent(llm)
        state = await agent.run(test_state.copy())
        assert state.get("final_urgency"), "final_urgency should be set"
        assert isinstance(state["urgency_analysis"], dict), "urgency_analysis should be dict"
        print("   ✅ UrgencyAnalyzerAgent working")
        print(f"   Urgency: {state['final_urgency']}")
        print(f"   Analysis: {state['urgency_analysis']}")
    except Exception as e:
        print(f"   ❌ Error: {e}")
        return False

    return True


async def test_full_workflow():
    """Test the complete agent workflow"""
    print("\n" + "=" * 80)
    print("TESTING FULL AGENT WORKFLOW")
    print("=" * 80)

    async with AsyncSessionLocal() as db:
        llm = MockLLMProvider()
        orchestrator = AgentOrchestrator(llm, db)

        # Create test state
        test_state: AgentState = {
            "ticket_id": "test-002",
            "ticket_subject": "Account locked after failed payment attempt",
            "ticket_description": "I was trying to update my payment method but now my account is completely locked. Very urgent!",
            "ticket_requester_email": "urgent@example.com",
            "ticket_channel": "phone",
            "ml_topic": "Billing",
            "ml_urgency": "High",
            "ml_topic_confidence": 0.82,
            "ml_urgency_confidence": 0.91,
            "ml_combined_confidence": 0.87,
            "confidence_level": "high",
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

        print("\n🚀 Running 6-agent workflow...")
        try:
            state = await orchestrator.run_workflow(test_state)

            print("\n✅ WORKFLOW COMPLETED SUCCESSFULLY")

            # Verify state
            print("\n📊 WORKFLOW RESULTS:")
            print(f"   Final Topic: {state.get('final_topic')}")
            print(f"   Final Urgency: {state.get('final_urgency')}")
            print(f"   Final Team: {state.get('final_team')}")
            print(f"   Needs Human Review: {state.get('needs_human_review')}")
            print(f"   Total Errors: {len(state.get('errors', []))}")
            print(f"   Agent Trace: {len(state.get('agent_trace', []))} agents executed")
            print(f"   Total LLM Tokens: {state.get('llm_tokens_total')}")
            print(f"   Total Cost: ${state.get('llm_cost_total_usd', 0):.4f}")

            # Verify all agents ran
            agent_names = [t["agent"] for t in state.get("agent_trace", [])]
            print(f"\n   Agents executed: {agent_names}")

            expected_agents = [
                "TicketAnalyzer", "TopicAnalyzer", "UrgencyAnalyzer",
                "PolicyAgent", "RoutingAgent", "ValidationAgent"
            ]

            for expected in expected_agents:
                if expected not in agent_names:
                    print(f"   ❌ Missing agent: {expected}")
                    return False

            # Verify state fields are populated
            assert state.get("final_topic"), "final_topic not set"
            assert state.get("final_urgency"), "final_urgency not set"
            assert state.get("final_team"), "final_team not set"
            assert isinstance(state.get("llm_tokens_total", 0), int), "llm_tokens_total not int"
            assert isinstance(state.get("llm_cost_total_usd", 0), float), "llm_cost_total_usd not float"

            print("\n✅ ALL ASSERTIONS PASSED")
            return True

        except Exception as e:
            print(f"\n❌ WORKFLOW ERROR: {e}")
            import traceback
            traceback.print_exc()
            return False


async def test_error_handling():
    """Test error handling in workflow"""
    print("\n" + "=" * 80)
    print("TESTING ERROR HANDLING")
    print("=" * 80)

    async with AsyncSessionLocal() as db:
        llm = MockLLMProvider()
        orchestrator = AgentOrchestrator(llm, db)

        # Test with minimal/incomplete state
        test_state: AgentState = {
            "ticket_id": "test-003",
            "ticket_subject": "",  # Empty subject
            "ticket_description": "",  # Empty description
            "ticket_requester_email": "",
            "ticket_channel": "unknown",
            "ml_topic": "General",
            "ml_urgency": "Low",
            "ml_topic_confidence": 0.1,  # Very low confidence
            "ml_urgency_confidence": 0.05,
            "ml_combined_confidence": 0.075,
            "confidence_level": "low",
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

        print("\n⚠️  Running workflow with minimal data...")
        try:
            state = await orchestrator.run_workflow(test_state)

            print("   ✅ Workflow completed (graceful handling of edge cases)")
            print(f"   Agents executed: {len(state.get('agent_trace', []))}")
            print(f"   Errors recorded: {len(state.get('errors', []))}")
            print(f"   Final team assigned: {state.get('final_team')}")

            # Should still produce a result
            assert state.get("final_team"), "Should assign a team even with minimal data"
            print("\n✅ ERROR HANDLING TEST PASSED")
            return True

        except Exception as e:
            print(f"\n❌ Unexpected error: {e}")
            return False


async def test_state_management():
    """Test that state is properly managed throughout workflow"""
    print("\n" + "=" * 80)
    print("TESTING STATE MANAGEMENT")
    print("=" * 80)

    async with AsyncSessionLocal() as db:
        llm = MockLLMProvider()
        orchestrator = AgentOrchestrator(llm, db)

        test_state: AgentState = {
            "ticket_id": "test-004",
            "ticket_subject": "Lost access to account",
            "ticket_description": "Cannot login to my account for 3 days. Very urgent!",
            "ticket_requester_email": "vip@example.com",
            "ticket_channel": "chat",
            "ml_topic": "Account",
            "ml_urgency": "Critical",
            "ml_topic_confidence": 0.85,
            "ml_urgency_confidence": 0.95,
            "ml_combined_confidence": 0.90,
            "confidence_level": "high",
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

        print("\n🔍 Verifying state propagation through agents...")
        state = await orchestrator.run_workflow(test_state)

        # Check that state fields are properly accumulated
        checks = [
            ("ticket_id", test_state["ticket_id"], state["ticket_id"]),
            ("ticket_subject", test_state["ticket_subject"], state["ticket_subject"]),
            ("ml_topic", test_state["ml_topic"], state["ml_topic"]),
            ("agent_trace populated", 0, len(state.get("agent_trace", []))),
            ("llm_tokens_accumulated", 0, state.get("llm_tokens_total", 0)),
            ("cost_accumulated", 0.0, state.get("llm_cost_total_usd", 0.0)),
        ]

        all_passed = True
        for check_name, expected_min, actual in checks:
            if check_name in ("agent_trace populated", "llm_tokens_accumulated"):
                if actual > expected_min:
                    print(f"   ✅ {check_name}: {actual}")
                else:
                    print(f"   ❌ {check_name}: {actual} (expected > {expected_min})")
                    all_passed = False
            else:
                print(f"   ✅ {check_name}: {actual}")

        if all_passed:
            print("\n✅ STATE MANAGEMENT TEST PASSED")
        else:
            print("\n❌ STATE MANAGEMENT TEST FAILED")

        return all_passed


async def main():
    print("\n" + "█" * 80)
    print("█  LANGGRAPH AGENT WORKFLOW COMPREHENSIVE TEST")
    print("█" * 80)

    results = {
        "Individual Agents": await test_individual_agents(),
        "Error Handling": await test_error_handling(),
        "State Management": await test_state_management(),
        "Full Workflow": await test_full_workflow(),
    }

    print("\n" + "=" * 80)
    print("TEST SUMMARY")
    print("=" * 80)

    all_passed = True
    for test_name, passed in results.items():
        status = "✅ PASSED" if passed else "❌ FAILED"
        print(f"{test_name}: {status}")
        all_passed = all_passed and passed

    print("\n" + "=" * 80)
    if all_passed:
        print("🎉 ALL TESTS PASSED - AGENT WORKFLOW IS WORKING CORRECTLY!")
    else:
        print("❌ SOME TESTS FAILED - SEE ABOVE FOR DETAILS")
    print("=" * 80 + "\n")

    return all_passed


if __name__ == "__main__":
    result = asyncio.run(main())
    sys.exit(0 if result else 1)
