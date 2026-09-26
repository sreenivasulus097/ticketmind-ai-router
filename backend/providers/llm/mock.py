import asyncio
import json
import logging
import random
from backend.providers.llm.base import BaseLLMProvider, LLMResponse

logger = logging.getLogger(__name__)


class MockLLMProvider(BaseLLMProvider):
    """Mock LLM that returns deterministic responses based on keywords in the prompt"""

    def __init__(self):
        self.model_name = "mock-1.0"
        self.call_count = 0

    async def complete(
        self,
        system_prompt: str,
        user_prompt: str,
        temperature: float = 0.1,
        max_tokens: int = 1000
    ) -> LLMResponse:
        """Return deterministic JSON response based on keywords in the prompt"""
        # Simulate latency
        await asyncio.sleep(random.uniform(0.1, 0.5))

        self.call_count += 1
        full_prompt = f"{system_prompt}\n{user_prompt}".lower()

        # Determine response type from prompt keywords
        if "ticket_analysis" in full_prompt or "analyze" in full_prompt:
            content = json.dumps({
                "main_issue": "Customer issue identification from ticket",
                "customer_sentiment": "neutral",
                "urgency_indicators": ["account", "payment"],
                "financial_impact": True,
                "missing_info": [],
                "key_entities": ["customer", "payment", "account"]
            })
        elif "topic" in full_prompt and "classify" in full_prompt:
            content = json.dumps({
                "topic": "Billing",
                "confidence": 0.89,
                "reasoning": "Keywords: payment, charge, invoice",
                "ml_agreement": True
            })
        elif "urgency" in full_prompt and "assess" in full_prompt:
            content = json.dumps({
                "urgency": "High",
                "confidence": 0.87,
                "reasoning": "Payment blocked, immediate impact",
                "escalation_required": False
            })
        elif "policy" in full_prompt or "routing" in full_prompt:
            content = json.dumps({
                "applicable_policy": "Billing escalation policy",
                "routing_guidance": "Route to billing team",
                "escalation_notes": "Standard billing issue"
            })
        elif "assign" in full_prompt or "propose" in full_prompt:
            content = json.dumps({
                "proposed_team": "Billing Team",
                "proposed_group_id": "billing-group-001",
                "proposed_priority": "normal",
                "confidence": 0.92,
                "reasoning": "Billing topic with normal urgency"
            })
        elif "valid" in full_prompt or "validation" in full_prompt:
            content = json.dumps({
                "is_valid": True,
                "validation_status": "valid",
                "issues_found": [],
                "final_recommendation": "Proceed with routing"
            })
        else:
            content = json.dumps({
                "status": "ok",
                "message": "Mock response"
            })

        tokens_used = len(full_prompt.split()) + len(content.split())
        cost_usd = (tokens_used / 1000) * 0.001  # Mock pricing

        logger.debug(f"Mock LLM call #{self.call_count}: {len(content)} chars response")

        return LLMResponse(
            content=content,
            tokens_used=tokens_used,
            cost_usd=cost_usd,
            model=self.model_name
        )

    def get_model_name(self) -> str:
        return self.model_name
