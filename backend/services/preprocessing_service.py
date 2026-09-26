import re
import logging
from dataclasses import dataclass

logger = logging.getLogger(__name__)


@dataclass
class ProcessedTicket:
    text: str
    word_count: int
    has_urgency_words: bool
    has_financial_words: bool
    has_account_words: bool
    has_fraud_words: bool
    sentiment_indicators: list[str]


class PreprocessingService:
    URGENCY_WORDS = {
        "urgent", "critical", "asap", "immediately", "emergency", "now",
        "right away", "help needed", "urgent", "emergency"
    }

    FINANCIAL_WORDS = {
        "payment", "charge", "bill", "invoice", "transaction", "fee", "cost",
        "price", "refund", "money", "dollar", "amount", "balance", "credit"
    }

    ACCOUNT_WORDS = {
        "account", "login", "password", "pin", "card", "access", "user",
        "username", "email", "profile", "settings"
    }

    FRAUD_WORDS = {
        "fraud", "unauthorized", "stolen", "compromised", "hacked", "fake",
        "illegal", "scam", "phishing", "malicious"
    }

    PII_PATTERNS = {
        "EMAIL": r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}",
        "PHONE": r"\b\d{3}[-.]?\d{3}[-.]?\d{4}\b",
        "CREDIT_CARD": r"\b\d{4}[\s-]?\d{4}[\s-]?\d{4}[\s-]?\d{4}\b",
        "SSN": r"\b\d{3}-\d{2}-\d{4}\b",
    }

    @staticmethod
    def clean_text(text: str) -> str:
        """Remove excessive whitespace and normalize unicode"""
        # Remove extra whitespace
        text = re.sub(r'\s+', ' ', text)
        text = text.strip()
        return text

    @staticmethod
    def mask_pii(text: str) -> str:
        """Mask personally identifiable information"""
        for pii_type, pattern in PreprocessingService.PII_PATTERNS.items():
            text = re.sub(pattern, f"[{pii_type}]", text, flags=re.IGNORECASE)
        return text

    @staticmethod
    def normalize_subject(subject: str) -> str:
        """Strip ticket number prefixes from subject"""
        # Remove patterns like "[TICKET-123]" or "#123:" at the start
        subject = re.sub(r"^\[?[A-Z]+-?\d+\]?[\s:]*", "", subject)
        return subject

    @staticmethod
    def extract_features(ticket_subject: str, ticket_description: str) -> dict:
        """Extract feature indicators from ticket text"""
        combined_text = f"{ticket_subject} {ticket_description}".lower()

        word_count = len(combined_text.split())
        has_urgency = any(word in combined_text for word in PreprocessingService.URGENCY_WORDS)
        has_financial = any(word in combined_text for word in PreprocessingService.FINANCIAL_WORDS)
        has_account = any(word in combined_text for word in PreprocessingService.ACCOUNT_WORDS)
        has_fraud = any(word in combined_text for word in PreprocessingService.FRAUD_WORDS)

        sentiment_indicators = []
        if has_urgency:
            sentiment_indicators.append("urgent")
        if has_fraud:
            sentiment_indicators.append("fraud_risk")
        if has_financial:
            sentiment_indicators.append("financial_impact")

        return {
            "word_count": word_count,
            "has_urgency_words": has_urgency,
            "has_financial_words": has_financial,
            "has_account_words": has_account,
            "has_fraud_words": has_fraud,
            "sentiment_indicators": sentiment_indicators,
        }

    def preprocess(
        self,
        subject: str,
        description: str
    ) -> ProcessedTicket:
        """Full preprocessing pipeline"""
        # Clean
        subject = self.clean_text(subject)
        description = self.clean_text(description)

        # Mask PII
        masked_subject = self.mask_pii(subject)
        masked_description = self.mask_pii(description)

        # Normalize subject
        normalized_subject = self.normalize_subject(subject)

        # Combine for processing
        combined_text = f"{normalized_subject} {masked_description}"

        # Extract features
        features = self.extract_features(subject, description)

        processed = ProcessedTicket(
            text=combined_text,
            word_count=features["word_count"],
            has_urgency_words=features["has_urgency_words"],
            has_financial_words=features["has_financial_words"],
            has_account_words=features["has_account_words"],
            has_fraud_words=features["has_fraud_words"],
            sentiment_indicators=features["sentiment_indicators"],
        )

        logger.debug(f"Preprocessed ticket: {processed.word_count} words, indicators={processed.sentiment_indicators}")
        return processed
