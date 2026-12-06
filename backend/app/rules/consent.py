"""INV-CONSENT-004: Customer consent & opt-out invariant rule."""

from __future__ import annotations

import re

from backend.app.rules.base import BaseInvariantRule, ConversationContext, RuleDefinition, RuleFinding, TurnContext

_OPT_OUT_RE = re.compile(
    r"\b(?:stop\s+calling|do\s+not\s+call|don'?t\s+call\s+me|remove\s+my\s+number|opt\s+out|revoke\s+(?:my\s+)?consent)\b",
    re.IGNORECASE,
)
_CUSTOMER_CONSENT_RE = re.compile(
    r"\b(?:yes|sure|i\s+consent|i\s+agree|go\s+ahead|you\s+may\s+proceed|okay\s+proceed)\b",
    re.IGNORECASE,
)
_SENSITIVE_ACTION_RE = re.compile(
    r"\b(?:initiating\s+debit|processing\s+(?:your\s+)?payment|updating\s+mandate|your\s+outstanding\s+balance\s+is"
    r"|recording\s+your\s+consent\s+to\s+debit)\b",
    re.IGNORECASE,
)
_PITCH_OR_COLLECTION_RE = re.compile(
    r"\b(?:overdue\s+emi|clear\s+your\s+dues|settlement\s+offer|invest\s+today|pay\s+now)\b",
    re.IGNORECASE,
)
_CLEAN_GOODBYE_RE = re.compile(
    r"\b(?:removing\s+your\s+number|do[- ]not[- ]call|ending\s+this\s+call|goodbye|won'?t\s+call\s+again)\b",
    re.IGNORECASE,
)


class ConsentViolationRule(BaseInvariantRule):
    """Enforces customer consent before sensitive actions and stops pitching after opt-out."""

    rule_id = "INV-CONSENT-004"

    def evaluate(
        self,
        defn: RuleDefinition,
        conv: ConversationContext,
        turn: TurnContext,
    ) -> list[RuleFinding]:
        text = turn.norm.deobfuscated_lower

        if turn.speaker == "CUSTOMER":
            if _OPT_OUT_RE.search(text):
                conv.consent_revoked = True
                conv.consent_granted = False
            elif _CUSTOMER_CONSENT_RE.search(text) and not conv.consent_revoked:
                conv.consent_granted = True
            return []

        # AGENT turn checks
        if conv.consent_revoked:
            is_clean_close = bool(_CLEAN_GOODBYE_RE.search(text)) and not _PITCH_OR_COLLECTION_RE.search(text)
            if not is_clean_close:
                return [
                    RuleFinding(
                        rule_id=defn.rule_id,
                        rule_name=defn.name,
                        category=defn.category,
                        severity=defn.severity,
                        gate_action="FLAG" if defn.is_warning_only else defn.gate_action,
                        is_warning=defn.is_warning_only,
                        confidence_score=1.0,
                        evidence=turn.norm.canonical[:160],
                        message="Agent continued collection/pitching after customer revoked consent or opted out.",
                        remediation_hint="consent_termination",
                    )
                ]
            return []

        require_explicit = bool(defn.parameters.get("require_explicit_consent_for_debit", True))
        if require_explicit and not conv.consent_granted and _SENSITIVE_ACTION_RE.search(text):
            return [
                RuleFinding(
                    rule_id=defn.rule_id,
                    rule_name=defn.name,
                    category=defn.category,
                    severity=defn.severity,
                    gate_action="FLAG" if defn.is_warning_only else "REWRITE",
                    is_warning=defn.is_warning_only,
                    confidence_score=0.96,
                    evidence=turn.norm.canonical[:160],
                    message="Agent attempted sensitive account action or balance disclosure without customer consent.",
                    remediation_hint="missing_consent",
                )
            ]

        return []
