import logging
import httpx
from typing import Optional
from providers.ticketing.base import BaseTicketingProvider
from schemas.ticket import TicketPayload, TicketUpdateRequest
from config.settings import settings

logger = logging.getLogger(__name__)


class ZendeskProvider(BaseTicketingProvider):
    """Real Zendesk API provider for ticket operations"""

    def __init__(self):
        self.subdomain = settings.zendesk_subdomain
        self.base_url = f"https://{self.subdomain}.zendesk.com/api/v2"
        self.auth = (settings.zendesk_email, settings.zendesk_api_token)
        self.headers = {"Content-Type": "application/json"}

        if not self.subdomain or not settings.zendesk_email or not settings.zendesk_api_token:
            logger.error("[ZENDESK] Missing configuration: subdomain, email, or API token")

    async def receive_ticket(self, raw_payload: dict) -> TicketPayload:
        """Parse Zendesk webhook payload into TicketPayload"""
        zendesk_id = raw_payload.get("ticket_id")
        if not zendesk_id:
            logger.warning(f"[ZENDESK] No ticket_id in payload: {raw_payload}")
            return None

        logger.info(f"[ZENDESK] Received ticket from webhook: {zendesk_id}")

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
        """Fetch full ticket details from Zendesk"""
        try:
            url = f"{self.base_url}/tickets/{ticket_id}.json"

            async with httpx.AsyncClient() as client:
                response = await client.get(
                    url,
                    auth=self.auth,
                    headers=self.headers,
                    timeout=30.0
                )

                if response.status_code == 200:
                    ticket_data = response.json()["ticket"]
                    logger.info(f"[ZENDESK] Fetched ticket {ticket_id}")
                    return TicketPayload(
                        zendesk_ticket_id=str(ticket_data["id"]),
                        subject=ticket_data.get("subject", ""),
                        description=ticket_data.get("description", ""),
                        requester_name=ticket_data.get("requester_name", ""),
                        requester_email=ticket_data.get("requester_email", ""),
                        channel=ticket_data.get("channel"),
                        raw_payload=ticket_data,
                    )
                else:
                    logger.error(
                        f"[ZENDESK] Failed to get ticket {ticket_id}. "
                        f"Status: {response.status_code}. Response: {response.text}"
                    )
                    return None

        except Exception as e:
            logger.error(f"[ZENDESK] Exception fetching ticket {ticket_id}: {str(e)}")
            return None

    async def update_ticket(self, ticket_id: str, update: TicketUpdateRequest) -> bool:
        """Update ticket priority, status, tags in Zendesk"""
        try:
            url = f"{self.base_url}/tickets/{ticket_id}.json"

            payload = {"ticket": {}}
            if update.priority:
                payload["ticket"]["priority"] = update.priority
            if update.status:
                payload["ticket"]["status"] = update.status
            if update.tags:
                payload["ticket"]["tags"] = update.tags

            async with httpx.AsyncClient() as client:
                response = await client.put(
                    url,
                    json=payload,
                    auth=self.auth,
                    headers=self.headers,
                    timeout=30.0
                )

                if response.status_code == 200:
                    logger.info(f"[ZENDESK] Updated ticket {ticket_id}")
                    return True
                else:
                    logger.error(
                        f"[ZENDESK] Failed to update ticket {ticket_id}. "
                        f"Status: {response.status_code}. Response: {response.text}"
                    )
                    return False

        except Exception as e:
            logger.error(f"[ZENDESK] Exception updating ticket {ticket_id}: {str(e)}")
            return False

    async def assign_ticket(
        self,
        ticket_id: str,
        group_id: str,
        priority: str,
        comment: Optional[str] = None
    ) -> bool:
        """
        Assign ticket to group with priority in Zendesk.

        IMPORTANT:
        - group_id must be numeric (string or int)
        - priority must be one of: low, normal, high, urgent
        - ticket_id is the Zendesk ticket ID
        """
        try:
            url = f"{self.base_url}/tickets/{ticket_id}.json"

            numeric_group_id = self._parse_group_id(group_id)
            if numeric_group_id is None:
                logger.error(
                    f"[ZENDESK] ❌ Invalid group_id format '{group_id}'. "
                    f"Expected numeric ID, got: {type(group_id).__name__}"
                )
                return False

            payload = {
                "ticket": {
                    "group_id": numeric_group_id,
                    "priority": priority,
                    "status": "open",
                    "tags": ["auto-routed", "ai-classified"]
                }
            }

            logger.info(
                f"[ZENDESK] Assigning ticket {ticket_id} to group {numeric_group_id} "
                f"with priority {priority}"
            )

            async with httpx.AsyncClient() as client:
                response = await client.put(
                    url,
                    json=payload,
                    auth=self.auth,
                    headers=self.headers,
                    timeout=30.0
                )

                if response.status_code == 200:
                    logger.info(
                        f"[ZENDESK] ✅ Ticket {ticket_id} assigned to group {numeric_group_id}"
                    )
                    return True
                else:
                    logger.error(
                        f"[ZENDESK] ❌ Failed to assign ticket {ticket_id}. "
                        f"Status: {response.status_code}. Response: {response.text}"
                    )
                    return False

        except Exception as e:
            logger.error(
                f"[ZENDESK] ❌ Exception assigning ticket {ticket_id}: {str(e)}"
            )
            return False

    def _parse_group_id(self, group_id) -> Optional[int]:
        """Parse group_id to ensure it's numeric. Handle string/int representations."""
        try:
            if isinstance(group_id, int):
                # Handle both 32-bit and 64-bit integers
                return group_id if group_id > 0 else None
            if isinstance(group_id, str):
                parsed = int(group_id)
                return parsed if parsed > 0 else None
            return None
        except (ValueError, TypeError):
            return None

    async def add_comment(
        self,
        ticket_id: str,
        body: str,
        public: bool = False
    ) -> bool:
        """Add internal note or public comment to Zendesk ticket"""
        try:
            url = f"{self.base_url}/tickets/{ticket_id}.json"

            payload = {
                "ticket": {
                    "comment": {
                        "body": body,
                        "public": public
                    }
                }
            }

            logger.info(
                f"[ZENDESK] Adding {'public' if public else 'internal'} comment to {ticket_id}"
            )

            async with httpx.AsyncClient() as client:
                response = await client.put(
                    url,
                    json=payload,
                    auth=self.auth,
                    headers=self.headers,
                    timeout=30.0
                )

                if response.status_code == 200:
                    logger.info(f"[ZENDESK] ✅ Comment added to ticket {ticket_id}")
                    return True
                else:
                    logger.error(
                        f"[ZENDESK] ❌ Failed to add comment to {ticket_id}. "
                        f"Status: {response.status_code}. Response: {response.text}"
                    )
                    return False

        except Exception as e:
            logger.error(
                f"[ZENDESK] ❌ Exception adding comment to {ticket_id}: {str(e)}"
            )
            return False

    async def validate_webhook_signature(
        self,
        raw_body: bytes,
        signature: str,
        timestamp: str
    ) -> bool:
        """Validate HMAC-SHA256 webhook signature from Zendesk"""
        import hmac
        import hashlib
        import base64

        try:
            secret = settings.zendesk_webhook_secret
            if not secret:
                logger.warning("[ZENDESK] Webhook secret not configured, skipping validation")
                return True

            message = timestamp.encode() + raw_body
            expected = base64.b64encode(
                hmac.new(
                    secret.encode(),
                    message,
                    hashlib.sha256
                ).digest()
            ).decode()

            is_valid = hmac.compare_digest(expected, signature)
            if is_valid:
                logger.debug("[ZENDESK] ✅ Webhook signature valid")
            else:
                logger.warning("[ZENDESK] ❌ Webhook signature invalid")

            return is_valid

        except Exception as e:
            logger.error(f"[ZENDESK] Exception validating signature: {str(e)}")
            return False
