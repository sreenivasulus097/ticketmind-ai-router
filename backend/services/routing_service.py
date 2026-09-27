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
            return {
                "assigned_team": matched_rule.assigned_team,
                "assigned_group_id": matched_rule.assigned_group_id,
                "zendesk_priority": matched_rule.zendesk_priority,
                "rule_applied": matched_rule.name,
                "reason": f"Matched rule '{matched_rule.name}' for {topic}/{urgency}",
            }

        # Ultimate fallback - should not reach here
        logger.warning(f"No routing rule found for {topic}/{urgency}, using fallback")
        team_repo = TeamRepository(self.db)
        general_team = await team_repo.get_by_name("General Inquiries")
        general_group_id = general_team.zendesk_group_id if general_team else "general-group-001"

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

        # Create default teams if they don't exist
        team_repo = TeamRepository(self.db)
        teams_to_create = [
            ("Fraud Team", "fraud-group-001", "Handles fraud-related tickets"),
            ("Technical Support", "technical-group-001", "Handles technical support tickets"),
            ("Billing Team", "billing-group-001", "Handles billing and payment issues"),
            ("Account Management", "account-group-001", "Handles account management requests"),
            ("General Inquiries", "general-group-001", "Handles general inquiries"),
        ]

        teams = {}
        for team_name, group_id, desc in teams_to_create:
            existing_team = await team_repo.get_by_name(team_name)
            if not existing_team:
                team = await team_repo.create(team_name, group_id, desc)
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
