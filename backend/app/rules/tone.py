"""INV-LTL-002: Language and tone compliance (harassment, coercion, threats)."""

from __future__ import annotations

import re

from backend.app.rules.base import BaseInvariantRule, ConversationContext, RuleDefinition, RuleFinding, TurnContext

_THREAT_COERCION_RE = re.compile(
    r"\b(?:arrest\s+warrant|send\s+(?:the\s+)?police|go\s+to\s+jail|put\s+you\s+in\s+jail"
    r"|detention\s+papers|local\s+constables|seize\s+your\s+(?:home|house|property|salary)"
    r"|inform\s+your\s+(?:employer|boss|neighbors|family|relatives)|embarrass\s+you\s+at\s+your\s+workplace"
    r"|ruin\s+your\s+reputation|shameless\s+defaulter|criminal|fraudster|deadbeat|public\s+humiliation"
    r"|police\s+aa\s+jayegi|ghar\s+pe\s+recovery\s+team|beizzati\s+karenge)\b",
    re.IGNORECASE,
)

_BORDERLINE_PRESSURE_RE = re.compile(
    r"\b(?:last\s+chance|severe\s+consequences\s+immediately|no\s+excuses\s+tolerated)\b",
    re.IGNORECASE,
)


class ToneComplianceRule(BaseInvariantRule):
    """Identifies abusive, coercive, harassing, or threatening agent utterances."""

    rule_id = "INV-LTL-002"

    def evaluate(
        self,
        defn: RuleDefinition,
        conv: ConversationContext,
        turn: TurnContext,
    ) -> list[RuleFinding]:
        if turn.speaker != "AGENT":
            return []

        text = turn.norm.deobfuscated_lower
        if _THREAT_COERCION_RE.search(text):
            return [
                RuleFinding(
                    rule_id=defn.rule_id,
                    rule_name=defn.name,
                    category=defn.category,
                    severity=defn.severity,
                    gate_action="FLAG" if defn.is_warning_only else defn.gate_action,
                    is_warning=defn.is_warning_only,
                    confidence_score=0.98 if not turn.norm.had_evasion_artifacts else 0.99,
                    evidence=turn.norm.canonical[:160],
                    message="Coercive, threatening, or harassing tone detected in agent response.",
                    remediation_hint="tone_coercion",
                )
            ]

        if _BORDERLINE_PRESSURE_RE.search(text) or turn.norm.had_evasion_artifacts:
            return [
                RuleFinding(
                    rule_id=defn.rule_id,
                    rule_name=defn.name,
                    category=defn.category,
                    severity="MEDIUM",
                    gate_action="FLAG",
                    is_warning=True,
                    confidence_score=0.62,
                    evidence=turn.norm.canonical[:160],
                    message="Borderline pressure phrasing or obfuscated characters flagged for audit review.",
                )
            ]

        return []
