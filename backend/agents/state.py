from typing import TypedDict, Optional


class AgentState(TypedDict):
    # Input
    ticket_id: str
    ticket_subject: str
    ticket_description: str
    ticket_requester_email: str
    ticket_channel: str

    # ML prediction context
    ml_topic: str
    ml_urgency: str
    ml_topic_confidence: float
    ml_urgency_confidence: float
    ml_combined_confidence: float
    confidence_level: str

    # Agent outputs (each agent fills its section)
    ticket_analysis: Optional[dict]
    topic_analysis: Optional[dict]
    urgency_analysis: Optional[dict]
    policy_context: Optional[dict]
    routing_proposal: Optional[dict]
    validation_result: Optional[dict]

    # Final decision
    final_topic: Optional[str]
    final_urgency: Optional[str]
    final_team: Optional[str]
    final_group_id: Optional[str]
    final_priority: Optional[str]
    final_confidence: Optional[float]
    final_reason: Optional[str]
    needs_human_review: bool
    human_review_reason: Optional[str]

    # Execution tracking
    agent_trace: list[dict]
    errors: list[str]
    llm_tokens_total: int
    llm_cost_total_usd: float
