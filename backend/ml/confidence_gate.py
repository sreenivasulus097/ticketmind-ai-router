from enum import Enum
from backend.ml.base import MLPrediction


class ConfidenceLevel(str, Enum):
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


class ConfidenceGate:
    def __init__(
        self,
        high_threshold: float,
        medium_threshold: float
    ):
        self.high_threshold = high_threshold
        self.medium_threshold = medium_threshold

    def evaluate(self, prediction: MLPrediction) -> ConfidenceLevel:
        """Evaluate confidence level based on combined_confidence"""
        if prediction.combined_confidence >= self.high_threshold:
            return ConfidenceLevel.HIGH
        elif prediction.combined_confidence >= self.medium_threshold:
            return ConfidenceLevel.MEDIUM
        else:
            return ConfidenceLevel.LOW

    def should_use_agents(self, level: ConfidenceLevel) -> bool:
        """Check if agents should be used for this confidence level"""
        return level in (ConfidenceLevel.MEDIUM, ConfidenceLevel.LOW)

    def should_human_review(self, level: ConfidenceLevel) -> bool:
        """Check if human review is needed for this confidence level"""
        return level == ConfidenceLevel.LOW
