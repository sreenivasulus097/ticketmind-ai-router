#!/usr/bin/env python
"""Debug test to verify each agent gets correct LLM responses"""

import asyncio
import sys
import os
import json

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from agents.orchestrator import (
    TicketAnalyzerAgent, TopicAnalyzerAgent, UrgencyAnalyzerAgent,
    PolicyAgent, RoutingAgent, ValidationAgent
)
from agents.state import AgentState
from providers.llm.mock import MockLLMProvider


class DebugMockLLMProvider(MockLLMProvider):
    """Extended mock provider with debug logging"""

    async def complete(self, system_prompt: str, user_prompt: str, temperature: float = 0.1, max_tokens: int = 1000):
        """Call parent and add debug logging"""
        response = await super().complete(system_prompt, user_prompt, temperature, max_tokens)

        print(f"\n📤 LLM Call #{self.call_count}:")
        print(f"   System Prompt (first 100 chars): {system_prompt[:100]}...")
        print(f"   User Prompt (first 100 chars): {user_prompt[:100]}...")
        print(f"   Response: {response.content[:150]}...")

        try:
            parsed = json.loads(response.content)
            print(f"   Keys: {list(parsed.keys())}")
        except:
            pass

        return response


async def test_agent_responses():
    """Test that each agent receives appropriate responses"""
    print("\n" + "=" * 80)
    print("TESTING AGENT-SPECIFIC LLM RESPONSES")
    print("=" * 80)

    llm = DebugMockLLMProvider()

    test_state: AgentState = {
        "ticket_id": "test-debug",
        "ticket_subject": "Payment processing error",
        "ticket_description": "Cannot process credit card payment",
        "ticket_requester_email": "user@example.com",
        "ticket_channel": "email",
        "ml_topic": "Billing",
        "ml_urgency": "High",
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

    print("\n" + "=" * 80)
    print("1. TICKET ANALYZER AGENT")
    print("=" * 80)
    agent = TicketAnalyzerAgent(llm)
    state = await agent.run(test_state.copy())
    print(f"✅ ticket_analysis keys: {list(state['ticket_analysis'].keys()) if isinstance(state['ticket_analysis'], dict) else 'NOT A DICT'}")
    expected_keys = {"main_issue", "customer_sentiment", "urgency_indicators", "financial_impact", "missing_info", "key_entities"}
    actual_keys = set(state['ticket_analysis'].keys()) if isinstance(state['ticket_analysis'], dict) else set()
    if actual_keys == expected_keys:
        print("✅ Response has correct keys")
    else:
        print(f"⚠️  Expected keys: {expected_keys}")
        print(f"⚠️  Actual keys: {actual_keys}")

    print("\n" + "=" * 80)
    print("2. TOPIC ANALYZER AGENT")
    print("=" * 80)
    agent = TopicAnalyzerAgent(llm)
    state = await agent.run(test_state.copy())
    print(f"✅ topic_analysis keys: {list(state['topic_analysis'].keys()) if isinstance(state['topic_analysis'], dict) else 'NOT A DICT'}")
    print(f"✅ final_topic: {state['final_topic']}")
    expected_keys = {"topic", "confidence", "reasoning", "ml_agreement"}
    actual_keys = set(state['topic_analysis'].keys()) if isinstance(state['topic_analysis'], dict) else set()
    if actual_keys == expected_keys:
        print("✅ Response has correct keys")
    else:
        print(f"⚠️  Expected keys: {expected_keys}")
        print(f"⚠️  Actual keys: {actual_keys}")

    print("\n" + "=" * 80)
    print("3. URGENCY ANALYZER AGENT")
    print("=" * 80)
    agent = UrgencyAnalyzerAgent(llm)
    state = await agent.run(test_state.copy())
    print(f"✅ urgency_analysis keys: {list(state['urgency_analysis'].keys()) if isinstance(state['urgency_analysis'], dict) else 'NOT A DICT'}")
    print(f"✅ final_urgency: {state['final_urgency']}")
    expected_keys = {"urgency", "confidence", "reasoning", "escalation_required"}
    actual_keys = set(state['urgency_analysis'].keys()) if isinstance(state['urgency_analysis'], dict) else set()
    if actual_keys == expected_keys:
        print("✅ Response has correct keys")
    else:
        print(f"⚠️  Expected keys: {expected_keys}")
        print(f"⚠️  Actual keys: {actual_keys}")


asyncio.run(test_agent_responses())
