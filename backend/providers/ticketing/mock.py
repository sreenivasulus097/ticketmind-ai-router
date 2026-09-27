import logging
from typing import Optional
from providers.ticketing.base import BaseTicketingProvider
from schemas.ticket import TicketPayload, TicketUpdateRequest

logger = logging.getLogger(__name__)


class MockTicketingProvider(BaseTicketingProvider):
    def __init__(self):
        self.tickets: dict[str, dict] = {}
        self._seed_tickets()

    def _seed_tickets(self) -> None:
        """Seed with example tickets covering all topics and urgencies"""
        examples = [
            {
                "zendesk_ticket_id": "MOCK-001",
                "subject": "Payment failed on my account",
                "description": "I tried to process a payment but it failed. Please help!",
                "requester_name": "John Doe",
                "requester_email": "john@example.com",
                "channel": "email",
            },
            {
                "zendesk_ticket_id": "MOCK-002",
                "subject": "Unauthorized transaction detected",
                "description": "I see a fraudulent charge on my account from yesterday",
                "requester_name": "Jane Smith",
                "requester_email": "jane@example.com",
                "channel": "chat",
            },
            {
                "zendesk_ticket_id": "MOCK-003",
                "subject": "App keeps crashing",
                "description": "The mobile app crashes whenever I try to login. Very frustrating!",
                "requester_name": "Bob Wilson",
                "requester_email": "bob@example.com",
                "channel": "web",
            },
            {
                "zendesk_ticket_id": "MOCK-004",
                "subject": "Account access issues",
                "description": "I cannot access my account with my password",
                "requester_name": "Alice Brown",
                "requester_email": "alice@example.com",
                "channel": "email",
            },
            {
                "zendesk_ticket_id": "MOCK-005",
                "subject": "Request refund for order",
                "description": "I would like a refund for order #12345",
                "requester_name": "Charlie Davis",
                "requester_email": "charlie@example.com",
                "channel": "email",
            },
            {
                "zendesk_ticket_id": "MOCK-006",
                "subject": "General inquiry",
                "description": "How do I update my profile information?",
                "requester_name": "Emma Johnson",
                "requester_email": "emma@example.com",
                "channel": "chat",
            },
            {
                "zendesk_ticket_id": "MOCK-007",
                "subject": "Invoice issue",
                "description": "The invoice amount doesn't match my order total",
                "requester_name": "Frank Miller",
                "requester_email": "frank@example.com",
                "channel": "email",
            },
            {
                "zendesk_ticket_id": "MOCK-008",
                "subject": "API error",
                "description": "Getting 500 errors when calling the API",
                "requester_name": "Grace Lee",
                "requester_email": "grace@example.com",
                "channel": "api",
            },
            {
                "zendesk_ticket_id": "MOCK-009",
                "subject": "Card compromised",
                "description": "My card was used for purchases I didn't make",
                "requester_name": "Henry White",
                "requester_email": "henry@example.com",
                "channel": "phone",
            },
            {
                "zendesk_ticket_id": "MOCK-010",
                "subject": "Feature request",
                "description": "Would love to have dark mode in the app",
                "requester_name": "Iris Green",
                "requester_email": "iris@example.com",
                "channel": "email",
            },
        ]

        for ticket in examples:
            self.tickets[ticket["zendesk_ticket_id"]] = {
                **ticket,
                "raw_payload": {"source": "mock"},
            }

        logger.info(f"Seeded {len(examples)} mock tickets")

    async def receive_ticket(self, raw_payload: dict) -> TicketPayload:
        """Parse real Zendesk webhook payload into TicketPayload"""
        # Extract ticket ID from Zendesk payload (ticket_id field)
        zendesk_id = raw_payload.get("ticket_id")
        if not zendesk_id:
            logger.warning(f"No ticket_id in payload: {raw_payload}")
            return None

        logger.info(f"Received ticket from Zendesk: {zendesk_id}")

        return TicketPayload(
            zendesk_ticket_id=str(zendesk_id),
            external_id=raw_payload.get("external_id"),
            subject=raw_payload.get("subject", "No Subject"),
            description=raw_payload.get("description", ""),
            requester_name=raw_payload.get("requester_name", "Unknown"),
            requester_email=raw_payload.get("requester_email", "unknown@example.com"),
            channel=raw_payload.get("channel"),
            raw_payload=raw_payload,
        )

    async def get_ticket(self, ticket_id: str) -> TicketPayload:
        """Fetch full ticket details from platform"""
        if ticket_id not in self.tickets:
            raise ValueError(f"Ticket {ticket_id} not found")
        ticket = self.tickets[ticket_id]
        return TicketPayload(**ticket)

    async def update_ticket(self, ticket_id: str, update: TicketUpdateRequest) -> bool:
        """Update ticket priority, status, tags"""
        if ticket_id not in self.tickets:
            return False
        if update.priority:
            self.tickets[ticket_id]["priority"] = update.priority
        if update.status:
            self.tickets[ticket_id]["status"] = update.status
        if update.tags:
            self.tickets[ticket_id]["tags"] = update.tags
        logger.info(f"Updated mock ticket {ticket_id}")
        return True

    async def assign_ticket(
        self,
        ticket_id: str,
        group_id: str,
        priority: str,
        comment: Optional[str] = None
    ) -> bool:
        """Assign ticket to a group with priority"""
        if ticket_id not in self.tickets:
            return False
        self.tickets[ticket_id]["assigned_group_id"] = group_id
        self.tickets[ticket_id]["priority"] = priority
        logger.info(f"Assigned mock ticket {ticket_id} to group {group_id}")
        return True

    async def add_comment(
        self,
        ticket_id: str,
        body: str,
        public: bool = False
    ) -> bool:
        """Add internal note or public comment"""
        if ticket_id not in self.tickets:
            return False
        if "comments" not in self.tickets[ticket_id]:
            self.tickets[ticket_id]["comments"] = []
        self.tickets[ticket_id]["comments"].append(
            {"body": body, "public": public}
        )
        logger.info(f"Added {'public' if public else 'internal'} comment to {ticket_id}")
        return True

    async def validate_webhook_signature(
        self,
        raw_body: bytes,
        signature: str,
        timestamp: str
    ) -> bool:
        """Validate HMAC-SHA256 webhook signature (always True in mock mode)"""
        logger.debug(f"Mock provider validating signature (always True)")
        return True
