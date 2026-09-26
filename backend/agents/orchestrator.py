import json
import logging
from backend.agents.state import AgentState
from backend.providers.llm.base import BaseLLMProvider
from backend.db.repositories.rule_repository import RuleRepository
from sqlalchemy.ext.asyncio import AsyncSession

logger = logging.getLogger(__name__)


class TicketAnalyzerAgent:
    def __init__(self, llm_provider: BaseLLMProvider):
        self.llm = llm_provider

    async def run(self, state: AgentState) -> AgentState:
        system_prompt = """You are analyzing a customer support ticket to extract key information.
Extract and return ONLY a valid JSON with these exact keys:
- main_issue: Brief summary of the issue
- customer_sentiment: neutral, negative, or positive
- urgency_indicators: list of urgency keywords found
- financial_impact: boolean
- missing_info: list of missing information
- key_entities: list of key entities mentioned"""

        user_prompt = f"""Subject: {state['ticket_subject']}
Description: {state['ticket_description']}

Analyze this ticket."""

        response = await self.llm.complete(system_prompt, user_prompt)

        try:
            analysis = json.loads(response.content)
        except:
            analysis = {"main_issue": state["ticket_subject"], "customer_sentiment": "neutral"}

        state["ticket_analysis"] = analysis
        state["agent_trace"].append(
            {
                "agent": "TicketAnalyzer",
                "tokens": response.tokens_used,
                "cost": response.cost_usd,
            }
        )
        state["llm_tokens_total"] += response.tokens_used
        state["llm_cost_total_usd"] += response.cost_usd

        return state


class TopicAnalyzerAgent:
    def __init__(self, llm_provider: BaseLLMProvider):
        self.llm = llm_provider

    async def run(self, state: AgentState) -> AgentState:
        system_prompt = """You are a topic classification expert for customer support.
Return ONLY valid JSON with these exact keys:
- topic: One of [Billing, Technical, Account, Fraud, Refund, General]
- confidence: float 0-1
- reasoning: string
- ml_agreement: boolean (does it match ML prediction)"""

        user_prompt = f"""Subject: {state['ticket_subject']}
Description: {state['ticket_description']}
ML Prediction: {state['ml_topic']} (confidence: {state['ml_topic_confidence']})

Determine the most accurate topic."""

        response = await self.llm.complete(system_prompt, user_prompt)

        try:
            analysis = json.loads(response.content)
            state["final_topic"] = analysis.get("topic", state["ml_topic"])
        except:
            state["final_topic"] = state["ml_topic"]

        state["topic_analysis"] = analysis
        state["agent_trace"].append(
            {
                "agent": "TopicAnalyzer",
                "tokens": response.tokens_used,
                "cost": response.cost_usd,
            }
        )
        state["llm_tokens_total"] += response.tokens_used
        state["llm_cost_total_usd"] += response.cost_usd

        return state


class UrgencyAnalyzerAgent:
    def __init__(self, llm_provider: BaseLLMProvider):
        self.llm = llm_provider

    async def run(self, state: AgentState) -> AgentState:
        system_prompt = """You are an urgency assessment expert for customer support.
Return ONLY valid JSON with these exact keys:
- urgency: One of [Critical, High, Medium, Low]
- confidence: float 0-1
- reasoning: string
- escalation_required: boolean"""

        user_prompt = f"""Subject: {state['ticket_subject']}
Description: {state['ticket_description']}
ML Prediction: {state['ml_urgency']} (confidence: {state['ml_urgency_confidence']})

Assess the true urgency."""

        response = await self.llm.complete(system_prompt, user_prompt)

        try:
            analysis = json.loads(response.content)
            state["final_urgency"] = analysis.get("urgency", state["ml_urgency"])
        except:
            state["final_urgency"] = state["ml_urgency"]

        state["urgency_analysis"] = analysis
        state["agent_trace"].append(
            {
                "agent": "UrgencyAnalyzer",
                "tokens": response.tokens_used,
                "cost": response.cost_usd,
            }
        )
        state["llm_tokens_total"] += response.tokens_used
        state["llm_cost_total_usd"] += response.cost_usd

        return state


class PolicyAgent:
    def __init__(self, llm_provider: BaseLLMProvider, routing_rules: list):
        self.llm = llm_provider
        self.routing_rules = routing_rules

    async def run(self, state: AgentState) -> AgentState:
        rules_text = "\n".join(
            [
                f"- Topic: {r.topic}, Urgency: {r.urgency or 'Any'} → Team: {r.assigned_team}, Priority: {r.zendesk_priority}"
                for r in self.routing_rules
            ]
        )

        system_prompt = f"""You are a routing policy specialist. You have these routing policies:
{rules_text}

Return ONLY valid JSON with these exact keys:
- applicable_policy: string
- routing_guidance: string
- escalation_notes: string"""

        user_prompt = f"""Topic: {state['final_topic']}
Urgency: {state['final_urgency']}
Analysis: {state['ticket_analysis']}

Which policy applies?"""

        response = await self.llm.complete(system_prompt, user_prompt)

        try:
            analysis = json.loads(response.content)
        except:
            analysis = {"applicable_policy": "standard", "routing_guidance": "Standard routing"}

        state["policy_context"] = analysis
        state["agent_trace"].append(
            {
                "agent": "PolicyAgent",
                "tokens": response.tokens_used,
                "cost": response.cost_usd,
            }
        )
        state["llm_tokens_total"] += response.tokens_used
        state["llm_cost_total_usd"] += response.cost_usd

        return state


class RoutingAgent:
    def __init__(self, llm_provider: BaseLLMProvider, routing_rules: list):
        self.llm = llm_provider
        self.routing_rules = routing_rules

    async def run(self, state: AgentState) -> AgentState:
        allowed_teams = list(set(r.assigned_team for r in self.routing_rules))
        teams_text = ", ".join(allowed_teams)

        system_prompt = f"""You are a ticket routing specialist. You can ONLY propose teams from this allowed list:
{teams_text}

You CANNOT invent teams. Your proposal must exactly match an allowed team.

Return ONLY valid JSON with these exact keys:
- proposed_team: string (MUST be from allowed list)
- proposed_group_id: string
- proposed_priority: string
- confidence: float 0-1
- reasoning: string"""

        user_prompt = f"""Topic: {state['final_topic']}
Urgency: {state['final_urgency']}
Policy: {state['policy_context']}

Propose routing from the allowed teams."""

        response = await self.llm.complete(system_prompt, user_prompt)

        try:
            proposal = json.loads(response.content)
            proposed_team = proposal.get("proposed_team")

            # Validate team is in allowed list
            if proposed_team not in allowed_teams:
                # Fallback to matching rule
                matching_rule = next(
                    (r for r in self.routing_rules if r.topic == state["final_topic"]),
                    None,
                )
                if matching_rule:
                    proposed_team = matching_rule.assigned_team
                else:
                    proposed_team = allowed_teams[0] if allowed_teams else "Support"

            state["final_team"] = proposed_team
            state["routing_proposal"] = proposal
        except:
            matching_rule = next(
                (r for r in self.routing_rules if r.topic == state["final_topic"]),
                None,
            )
            state["final_team"] = matching_rule.assigned_team if matching_rule else "Support"

        state["agent_trace"].append(
            {
                "agent": "RoutingAgent",
                "tokens": response.tokens_used,
                "cost": response.cost_usd,
            }
        )
        state["llm_tokens_total"] += response.tokens_used
        state["llm_cost_total_usd"] += response.cost_usd

        return state


class ValidationAgent:
    def __init__(self, llm_provider: BaseLLMProvider, routing_rules: list):
        self.llm = llm_provider
        self.routing_rules = routing_rules

    async def run(self, state: AgentState) -> AgentState:
        allowed_teams = list(set(r.assigned_team for r in self.routing_rules))

        system_prompt = """You are a routing validation specialist. Validate the proposed routing.
Return ONLY valid JSON with these exact keys:
- is_valid: boolean
- validation_status: string (valid, invalid, or needs_review)
- issues_found: list of strings
- final_recommendation: string"""

        user_prompt = f"""Proposed Team: {state['final_team']}
Topic: {state['final_topic']}
Urgency: {state['final_urgency']}
Allowed Teams: {', '.join(allowed_teams)}

Is the routing valid?"""

        response = await self.llm.complete(system_prompt, user_prompt)

        try:
            validation = json.loads(response.content)
            state["validation_result"] = validation

            # If not valid or needs review, flag for human review
            if validation.get("validation_status") in ("invalid", "needs_review"):
                state["needs_human_review"] = True
                state["human_review_reason"] = f"Validation: {validation.get('final_recommendation')}"
        except:
            state["validation_result"] = {"is_valid": True, "validation_status": "valid"}

        state["agent_trace"].append(
            {
                "agent": "ValidationAgent",
                "tokens": response.tokens_used,
                "cost": response.cost_usd,
            }
        )
        state["llm_tokens_total"] += response.tokens_used
        state["llm_cost_total_usd"] += response.cost_usd

        return state


class AgentOrchestrator:
    def __init__(self, llm_provider: BaseLLMProvider, db: AsyncSession):
        self.llm = llm_provider
        self.db = db
        self.routing_rules = None

    async def initialize(self):
        """Load routing rules from DB"""
        rule_repo = RuleRepository(self.db)
        self.routing_rules = await rule_repo.get_all_active()

    async def run_workflow(self, state: AgentState) -> AgentState:
        """Run the 6-agent workflow"""
        logger.info(f"Starting agent workflow for ticket {state['ticket_id']}")

        try:
            # Initialize
            state["agent_trace"] = []
            state["errors"] = []
            state["llm_tokens_total"] = 0
            state["llm_cost_total_usd"] = 0.0
            state["needs_human_review"] = False
            state["final_topic"] = state["ml_topic"]
            state["final_urgency"] = state["ml_urgency"]
            state["final_team"] = None

            if not self.routing_rules:
                await self.initialize()

            # Run agents in sequence
            agents = [
                TicketAnalyzerAgent(self.llm),
                TopicAnalyzerAgent(self.llm),
                UrgencyAnalyzerAgent(self.llm),
                PolicyAgent(self.llm, self.routing_rules),
                RoutingAgent(self.llm, self.routing_rules),
                ValidationAgent(self.llm, self.routing_rules),
            ]

            for agent in agents:
                try:
                    state = await agent.run(state)
                except Exception as e:
                    logger.error(f"Error in agent {agent.__class__.__name__}: {e}")
                    state["errors"].append(str(e))

            # If 3+ errors, escalate to human
            if len(state["errors"]) >= 3:
                state["needs_human_review"] = True
                state["human_review_reason"] = f"Too many agent errors: {len(state['errors'])}"

            logger.info(
                f"Agent workflow complete for {state['ticket_id']}: "
                f"team={state['final_team']}, human_review={state['needs_human_review']}"
            )

            return state

        except Exception as e:
            logger.error(f"Fatal error in workflow: {e}")
            state["errors"].append(f"Fatal: {str(e)}")
            state["needs_human_review"] = True
            return state
