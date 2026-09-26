from enum import Enum


class TicketStatus(str, Enum):
    RECEIVED = "received"
    PREPROCESSING = "preprocessing"
    CLASSIFYING = "classifying"
    ROUTING = "routing"
    ROUTED = "routed"
    HUMAN_REVIEW = "human_review"
    FAILED = "failed"


class TicketTopic(str, Enum):
    BILLING = "Billing"
    TECHNICAL = "Technical"
    ACCOUNT = "Account"
    FRAUD = "Fraud"
    REFUND = "Refund"
    GENERAL = "General"


class TicketUrgency(str, Enum):
    CRITICAL = "Critical"
    HIGH = "High"
    MEDIUM = "Medium"
    LOW = "Low"


class RoutingPath(str, Enum):
    HIGH_CONFIDENCE = "high_confidence"
    AGENT_WORKFLOW = "agent_workflow"
    HUMAN_REVIEW = "human_review"


class ReviewStatus(str, Enum):
    PENDING = "pending"
    APPROVED = "approved"
    MODIFIED = "modified"
    REJECTED = "rejected"


class ZendeskPriority(str, Enum):
    LOW = "low"
    NORMAL = "normal"
    HIGH = "high"
    URGENT = "urgent"
