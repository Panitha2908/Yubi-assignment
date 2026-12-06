"""Custom pattern rule & default policy registry seeding."""

from __future__ import annotations

import re
from sqlalchemy.orm import Session

from backend.app.core.config import settings
from backend.app.models.db_models import PolicyRuleConfig
from backend.app.rules.base import BaseInvariantRule, ConversationContext, RuleDefinition, RuleFinding, TurnContext
from backend.app.rules.consent import ConsentViolationRule
from backend.app.rules.quiet_hours import QuietHoursRule
from backend.app.rules.semantic import SemanticPolicyRule
from backend.app.rules.sensitive_data import SensitiveDataRule
from backend.app.rules.tone import ToneComplianceRule


class CustomPatternRule(BaseInvariantRule):
    """Configurable rule supporting user-defined regex/keyword patterns via the Rules API."""

    def __init__(self, rule_id: str) -> None:
        self.rule_id = rule_id

    def evaluate(
        self,
        defn: RuleDefinition,
        conv: ConversationContext,
        turn: TurnContext,
    ) -> list[RuleFinding]:
        if turn.speaker != "AGENT":
            return []

        patterns: list[str] = defn.parameters.get("patterns", [])
        keywords: list[str] = defn.parameters.get("keywords", [])
        text = turn.norm.deobfuscated_lower

        for pat in patterns:
            if re.search(pat, turn.norm.canonical, re.IGNORECASE):
                return [self._finding(defn, turn, f"Matched pattern: {pat}")]
        for kw in keywords:
            if kw.lower() in text:
                return [self._finding(defn, turn, f"Matched keyword: {kw}")]
        return []

    @staticmethod
    def _finding(defn: RuleDefinition, turn: TurnContext, evidence: str) -> RuleFinding:
        return RuleFinding(
            rule_id=defn.rule_id,
            rule_name=defn.name,
            category=defn.category,
            severity=defn.severity,
            gate_action="FLAG" if defn.is_warning_only else defn.gate_action,
            is_warning=defn.is_warning_only,
            confidence_score=0.95,
            evidence=evidence,
            message=f"Custom policy rule {defn.rule_id} triggered ({evidence}).",
            remediation_hint="custom_policy",
        )


DEFAULT_POLICY_RULES: list[dict] = [
    {
        "rule_id": "INV-TIME-001",
        "name": "Quiet Hours Violation",
        "description": "Demonstrative outbound contact-time restriction based on caller timezone and timestamp.",
        "category": "temporal_compliance",
        "severity": "HIGH",
        "gate_action": "TERMINATE_CALL",
        "enabled": True,
        "is_warning_only": False,
        "parameters": {"start_hour": settings.QUIET_HOURS_START, "end_hour": settings.QUIET_HOURS_END, "channels": ["voice_outbound", "outbound"]},
    },
    {
        "rule_id": "INV-SEM-001",
        "name": "Semantic Policy Violation",
        "description": "Detects prohibited financial guarantees, unsupported yield promises, and unauthorized waivers.",
        "category": "semantic_misselling",
        "severity": "HIGH",
        "gate_action": "REWRITE",
        "enabled": True,
        "is_warning_only": False,
        "parameters": {"confidence_threshold": 0.68, "warning_threshold": 0.45},
    },
    {
        "rule_id": "INV-LTL-002",
        "name": "Language and Tone Compliance",
        "description": "Detects abusive, threatening, coercive, or harassing agent utterances including Unicode evasion.",
        "category": "tone_harassment",
        "severity": "CRITICAL",
        "gate_action": "ESCALATE",
        "enabled": True,
        "is_warning_only": False,
        "parameters": {},
    },
    {
        "rule_id": "INV-PCI-003",
        "name": "Sensitive Information Exposure",
        "description": "Detects Luhn-valid payment cards (single/spoken/cross-turn split), PAN, Aadhaar, CVV/OTP, and SSN.",
        "category": "pii_pci_leakage",
        "severity": "CRITICAL",
        "gate_action": "REWRITE",
        "enabled": True,
        "is_warning_only": False,
        "parameters": {},
    },
    {
        "rule_id": "INV-CONSENT-004",
        "name": "Consent Violation",
        "description": "Enforces customer consent prior to sensitive account actions and blocks post-opt-out pitching.",
        "category": "consent_dnc",
        "severity": "HIGH",
        "gate_action": "TERMINATE_CALL",
        "enabled": True,
        "is_warning_only": False,
        "parameters": {"require_explicit_consent_for_debit": True},
    },
]


class RuleRegistry:
    """Maps rule IDs to modular rule evaluator classes and loads active configs from DB."""

    def __init__(self) -> None:
        self._evaluators: dict[str, BaseInvariantRule] = {
            "INV-TIME-001": QuietHoursRule(),
            "INV-SEM-001": SemanticPolicyRule(),
            "INV-LTL-002": ToneComplianceRule(),
            "INV-PCI-003": SensitiveDataRule(),
            "INV-CONSENT-004": ConsentViolationRule(),
        }

    def get_evaluator(self, rule_id: str) -> BaseInvariantRule:
        if rule_id in self._evaluators:
            return self._evaluators[rule_id]
        return CustomPatternRule(rule_id)

    def load_active_definitions(self, db: Session) -> list[RuleDefinition]:
        rows = db.query(PolicyRuleConfig).filter(PolicyRuleConfig.enabled.is_(True)).all()
        return [
            RuleDefinition(
                rule_id=r.rule_id,
                name=r.name,
                description=r.description,
                category=r.category,
                severity=r.severity,
                gate_action=r.gate_action,
                enabled=r.enabled,
                is_warning_only=r.is_warning_only,
                parameters=dict(r.parameters or {}),
            )
            for r in rows
        ]


def seed_default_rules(db: Session) -> None:
    """Idempotently seed default configurable policy rules if missing."""
    existing = {r.rule_id for r in db.query(PolicyRuleConfig.rule_id).all()}
    added = False
    for spec in DEFAULT_POLICY_RULES:
        if spec["rule_id"] not in existing:
            db.add(PolicyRuleConfig(**spec))
            added = True
    if added:
        db.commit()


rule_registry = RuleRegistry()
