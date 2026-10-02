import logging
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from sqlalchemy.orm import selectinload
from db.base import RoutingRule, Team
from db.repositories.team_repository import TeamRepository
from models.enums import RoutingPath, ZendeskPriority

logger = logging.getLogger(__name__)


class RoutingRuleEngine:
    def __init__(self, db: AsyncSession):
        self.db = db
        self.rules_cache = None
        from config.settings import settings
        self.settings = settings

        # Map team names to Zendesk numeric group IDs
        # Use actual group IDs from settings, or use safe default IDs if not configured
        self.team_group_id_map = {
            "Fraud Team": settings.zendesk_fraud_group_id or 1001,
            "Technical Support": settings.zendesk_technical_group_id or 1002,
            "Billing Team": settings.zendesk_billing_group_id or 1003,
            "Account Management": settings.zendesk_account_group_id or 1004,
            "General Inquiries": settings.zendesk_general_group_id or 1005,
        }

    def get_numeric_group_id(self, team_name: str) -> int:
        """Get numeric Zendesk group ID for a team, from settings if available"""
        return self.team_group_id_map.get(team_name, 1005)

    async def load_rules(self) -> None:
        """Load routing rules from database"""
        stmt = select(RoutingRule).where(RoutingRule.is_active == True).order_by(RoutingRule.priority_order)
        result = await self.db.execute(stmt)
        self.rules_cache = result.scalars().all()
        logger.info(f"Loaded {len(self.rules_cache)} routing rules")

    async def route(
        self,
        topic: str,
        urgency: str,
        confidence: float
    ) -> dict:
        """
        Route a ticket based on topic and urgency.
        Returns routing decision with team, group_id, priority, and reason.
        """
        if not self.rules_cache:
            await self.load_rules()

        # Match topic first, then urgency
        matched_rule = None
        for rule in self.rules_cache:
            if rule.topic == topic:
                if rule.urgency is None or rule.urgency == urgency:
                    matched_rule = rule
                    break

        if not matched_rule:
            # Fallback: use General topic rule
            for rule in self.rules_cache:
                if rule.topic == "General":
                    matched_rule = rule
                    break

        if matched_rule:
            logger.info(f"Routing matched rule: {matched_rule.name} for topic={topic}, urgency={urgency}")
            # Use numeric group ID from settings if available
            group_id = self.get_numeric_group_id(matched_rule.assigned_team)
            if group_id == 0:
                # Fallback to database value if settings not configured
                group_id = matched_rule.assigned_group_id
            return {
                "assigned_team": matched_rule.assigned_team,
                "assigned_group_id": group_id,
                "zendesk_priority": matched_rule.zendesk_priority,
                "rule_applied": matched_rule.name,
                "reason": f"Matched rule '{matched_rule.name}' for {topic}/{urgency}",
            }

        # Ultimate fallback - should not reach here
        logger.warning(f"No routing rule found for {topic}/{urgency}, using fallback")
        general_group_id = self.get_numeric_group_id("General Inquiries")
        if general_group_id == 0:
            # Only use database value as last resort
            team_repo = TeamRepository(self.db)
            general_team = await team_repo.get_by_name("General Inquiries")
            general_group_id = general_team.zendesk_group_id if general_team else 0

        return {
            "assigned_team": "General Inquiries",
            "assigned_group_id": general_group_id,
            "zendesk_priority": "normal",
            "rule_applied": None,
            "reason": "Fallback routing - no matching rule found",
        }

    async def seed_default_rules(self) -> None:
        """Create default teams and routing rules if they don't exist"""
        existing_rules = await self.db.execute(select(RoutingRule))
        if existing_rules.scalars().first():
            logger.info("Routing rules already exist, skipping seed")
            return

        # Map teams to their Zendesk numeric group IDs from settings
        from config.settings import settings

        teams_to_create = [
            ("Fraud Team", settings.zendesk_fraud_group_id or 1001, "Handles fraud-related tickets"),
            ("Technical Support", settings.zendesk_technical_group_id or 1002, "Handles technical support tickets"),
            ("Billing Team", settings.zendesk_billing_group_id or 1003, "Handles billing and payment issues"),
            ("Account Management", settings.zendesk_account_group_id or 1004, "Handles account management requests"),
            ("General Inquiries", settings.zendesk_general_group_id or 1005, "Handles general inquiries"),
        ]

        # Create default teams if they don't exist
        team_repo = TeamRepository(self.db)
        teams = {}
        for team_name, group_id, desc in teams_to_create:
            existing_team = await team_repo.get_by_name(team_name)
            if not existing_team:
                team = await team_repo.create(team_name, str(group_id), desc)
                teams[team_name] = team
            else:
                teams[team_name] = existing_team

        # Create routing rules using team group IDs from database
        rules = [
            RoutingRule(
                name="Fraud Critical",
                topic="Fraud",
                urgency="Critical",
                assigned_team="Fraud Team",
                assigned_group_id=teams["Fraud Team"].zendesk_group_id,
                zendesk_priority="urgent",
                priority_order=1,
                is_active=True,
            ),
            RoutingRule(
                name="Fraud Any",
                topic="Fraud",
                urgency=None,
                assigned_team="Fraud Team",
                assigned_group_id=teams["Fraud Team"].zendesk_group_id,
                zendesk_priority="urgent",
                priority_order=2,
                is_active=True,
            ),
            RoutingRule(
                name="Technical High",
                topic="Technical",
                urgency="High",
                assigned_team="Technical Support",
                assigned_group_id=teams["Technical Support"].zendesk_group_id,
                zendesk_priority="high",
                priority_order=3,
                is_active=True,
            ),
            RoutingRule(
                name="Technical Any",
                topic="Technical",
                urgency=None,
                assigned_team="Technical Support",
                assigned_group_id=teams["Technical Support"].zendesk_group_id,
                zendesk_priority="normal",
                priority_order=4,
                is_active=True,
            ),
            RoutingRule(
                name="Billing High",
                topic="Billing",
                urgency="High",
                assigned_team="Billing Team",
                assigned_group_id=teams["Billing Team"].zendesk_group_id,
                zendesk_priority="high",
                priority_order=5,
                is_active=True,
            ),
            RoutingRule(
                name="Billing Any",
                topic="Billing",
                urgency=None,
                assigned_team="Billing Team",
                assigned_group_id=teams["Billing Team"].zendesk_group_id,
                zendesk_priority="normal",
                priority_order=6,
                is_active=True,
            ),
            RoutingRule(
                name="Account Any",
                topic="Account",
                urgency=None,
                assigned_team="Account Management",
                assigned_group_id=teams["Account Management"].zendesk_group_id,
                zendesk_priority="normal",
                priority_order=7,
                is_active=True,
            ),
            RoutingRule(
                name="Refund Any",
                topic="Refund",
                urgency=None,
                assigned_team="Billing Team",
                assigned_group_id=teams["Billing Team"].zendesk_group_id,
                zendesk_priority="normal",
                priority_order=8,
                is_active=True,
            ),
            RoutingRule(
                name="General Any",
                topic="General",
                urgency=None,
                assigned_team="General Inquiries",
                assigned_group_id=teams["General Inquiries"].zendesk_group_id,
                zendesk_priority="low",
                priority_order=9,
                is_active=True,
            ),
        ]

        for rule in rules:
            self.db.add(rule)

        await self.db.commit()
        logger.info(f"Seeded {len(teams)} teams and {len(rules)} default routing rules")
        self.rules_cache = None  # Clear cache to force reload
