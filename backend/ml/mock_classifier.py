import asyncio
import logging
import time
import random
from backend.ml.base import BaseMLClassifier, MLPrediction

logger = logging.getLogger(__name__)


class MockMLClassifier(BaseMLClassifier):
    """Mock classifier using keyword matching rules - NOT random"""

    def __init__(self):
        self.model_version = "mock-1.0.0"
        self.rules = {
            "Billing": {
                "keywords": ["payment", "charge", "bill", "invoice", "transaction", "fee"],
                "urgency_map": {"high": 0.95, "critical": 0.45},
            },
            "Fraud": {
                "keywords": ["fraud", "unauthorized", "stolen", "compromised", "hacked"],
                "urgency_map": {"critical": 0.98, "high": 0.45},
            },
            "Technical": {
                "keywords": ["app", "crash", "error", "down", "broken", "technical", "not working", "bug"],
                "urgency_map": {"high": 0.92, "medium": 0.45},
            },
            "Account": {
                "keywords": ["account", "login", "password", "pin", "card", "access"],
                "urgency_map": {"medium": 0.85, "high": 0.45},
            },
            "Refund": {
                "keywords": ["refund", "return", "money back", "reimburse", "refund"],
                "urgency_map": {"medium": 0.80, "low": 0.45},
            },
        }

    async def predict(self, text: str) -> MLPrediction:
        """Predict topic and urgency using deterministic keyword matching"""
        start_time = time.time()

        # Simulate latency
        await asyncio.sleep(0.05 + (random.random() * 0.1))

        text_lower = text.lower()

        # Find matching topic
        matched_topic = "General"
        topic_confidence = 0.55
        topic_matched_keywords = []

        for topic, rule in self.rules.items():
            for keyword in rule["keywords"]:
                if keyword in text_lower:
                    matched_topic = topic
                    topic_confidence = 0.92
                    topic_matched_keywords.append(keyword)
                    break
            if matched_topic != "General":
                break

        # Determine urgency based on keywords
        urgency = "Low"
        urgency_confidence = 0.60

        urgency_keywords = {
            "Critical": ["urgent", "critical", "immediately", "asap", "emergency", "fraud"],
            "High": ["important", "payment", "blocked", "error", "broken", "crash"],
            "Medium": ["soon", "help needed", "issue", "problem"],
            "Low": ["general", "info", "question"],
        }

        for level, keywords in urgency_keywords.items():
            for keyword in keywords:
                if keyword in text_lower:
                    urgency = level
                    urgency_confidence = 0.85
                    break
            if urgency != "Low":
                break

        # If fraud detected, escalate urgency
        if matched_topic == "Fraud":
            urgency = "Critical"
            urgency_confidence = 0.98

        combined_confidence = (topic_confidence + urgency_confidence) / 2

        latency_ms = int((time.time() - start_time) * 1000)

        raw_scores = {
            "topic_scores": {
                "Billing": 0.15,
                "Fraud": 0.10,
                "Technical": 0.20,
                "Account": 0.18,
                "Refund": 0.12,
                "General": 0.25,
            },
            "urgency_scores": {
                "Critical": 0.15,
                "High": 0.35,
                "Medium": 0.35,
                "Low": 0.15,
            },
            "matched_keywords": topic_matched_keywords,
        }

        logger.debug(
            f"MockClassifier prediction: topic={matched_topic} ({topic_confidence:.2f}), "
            f"urgency={urgency} ({urgency_confidence:.2f}), combined={combined_confidence:.2f}"
        )

        return MLPrediction(
            topic=matched_topic,
            topic_confidence=topic_confidence,
            urgency=urgency,
            urgency_confidence=urgency_confidence,
            combined_confidence=combined_confidence,
            model_version=self.model_version,
            raw_scores=raw_scores,
            latency_ms=latency_ms,
        )

    def get_model_version(self) -> str:
        return self.model_version

    def is_ready(self) -> bool:
        return True
