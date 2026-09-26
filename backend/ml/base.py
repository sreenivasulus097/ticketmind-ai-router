from abc import ABC, abstractmethod
from dataclasses import dataclass


@dataclass
class MLPrediction:
    topic: str
    topic_confidence: float
    urgency: str
    urgency_confidence: float
    combined_confidence: float
    model_version: str
    raw_scores: dict
    latency_ms: int


class BaseMLClassifier(ABC):

    @abstractmethod
    async def predict(self, text: str) -> MLPrediction:
        pass

    @abstractmethod
    def get_model_version(self) -> str:
        pass

    @abstractmethod
    def is_ready(self) -> bool:
        pass
