from pydantic_settings import BaseSettings
from typing import Optional


class Settings(BaseSettings):
    # Database
    database_url: str = "postgresql+asyncpg://postgres:postgres@localhost:5432/ticket_router"

    # Azure Service Bus
    azure_service_bus_connection_string: str = ""
    azure_service_bus_queue_name: str = "ticket-processing"

    # Zendesk
    zendesk_subdomain: str = ""
    zendesk_email: str = ""
    zendesk_api_token: str = ""
    zendesk_webhook_secret: str = ""
    # Zendesk group IDs (must be numeric - from https://subdomain.zendesk.com/agent/admin/groups)
    # Defaults to 0 if not set. Get actual IDs from: https://subdomain.zendesk.com/agent/admin/groups
    zendesk_fraud_group_id: int | None = None
    zendesk_technical_group_id: int | None = None
    zendesk_billing_group_id: int | None = None
    zendesk_account_group_id: int | None = None
    zendesk_general_group_id: int | None = None

    # LLM
    llm_provider: str = "mock"  # mock | openai | anthropic
    llm_api_key: str = ""
    llm_model: str = "gpt-4o-mini"

    # OpenAI
    openai_api_key: str = ""  # Set via OPENAI_API_KEY env var
    openai_model: str = "gpt-4"  # gpt-4 | gpt-3.5-turbo

    # ML Model
    ml_model_path: str = "./trained_model"
    ml_provider: str = "mock"  # mock | distilbert

    # Confidence Thresholds
    high_confidence_threshold: float = 0.85
    medium_confidence_threshold: float = 0.60

    # Providers
    ticketing_provider: str = "mock"  # mock | zendesk
    queue_provider: str = "mock"  # mock | azure_service_bus

    # App
    environment: str = "development"
    secret_key: str = "dev-secret-key-change-in-production"
    cors_origins: list[str] = ["http://localhost:5173"]

    class Config:
        env_file = ".env"
        case_sensitive = False


settings = Settings()
