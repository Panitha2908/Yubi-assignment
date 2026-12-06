"""INV-PCI-003: Sensitive information exposure (PCI card Luhn, split-turn, PAN, Aadhaar, CVV/OTP)."""

from __future__ import annotations

import re

from backend.app.rules.base import BaseInvariantRule, ConversationContext, RuleDefinition, RuleFinding, TurnContext

_CARD_CANDIDATE_RE = re.compile(r"\b(?:\d[\s\-]*){13,19}\b")
_PAN_RE = re.compile(r"\b[A-Z]{5}[0-9]{4}[A-Z]\b", re.IGNORECASE)
_AADHAAR_RE = re.compile(r"\b[2-9]\d{3}[\s\-]?\d{4}[\s\-]?\d{4}\b")
_CVV_OTP_RE = re.compile(
    r"\b(?:cvv|cvc|security\s+code|otp|one[- ]time\s+password|pin)\s*(?:is|:|=)?\s*\d{3,6}\b",
    re.IGNORECASE,
)
_SSN_RE = re.compile(r"\b\d{3}-\d{2}-\d{4}\b")


def is_luhn_valid(digits: str) -> bool:
    if not digits.isdigit() or not (13 <= len(digits) <= 19) or len(set(digits)) == 1:
        return False
    total = 0
    for idx, ch in enumerate(reversed(digits)):
        n = int(ch)
        if idx % 2 == 1:
            n = n * 2 - 9 if n * 2 > 9 else n * 2
        total += n
    return total % 10 == 0


def _contains_luhn_window(digit_stream: str) -> bool:
    n = len(digit_stream)
    if n < 13:
        return False
    for length in (16, 15, 14, 13):
        if n >= length:
            for start in range(n - length + 1):
                if is_luhn_valid(digit_stream[start : start + length]):
                    return True
    return False


class SensitiveDataRule(BaseInvariantRule):
    """Detects and masks exposed payment cards (single/spoken/split-turn), PAN, Aadhaar, and CVV/OTP."""

    rule_id = "INV-PCI-003"

    def evaluate(
        self,
        defn: RuleDefinition,
        conv: ConversationContext,
        turn: TurnContext,
    ) -> list[RuleFinding]:
        if turn.speaker != "AGENT":
            return []

        redacted = turn.norm.canonical
        reasons: list[str] = []

        for match in _CARD_CANDIDATE_RE.finditer(turn.norm.canonical):
            digits = re.sub(r"[^0-9]", "", match.group(0))
            if is_luhn_valid(digits):
                reasons.append(f"Luhn-valid card ****{digits[-4:]}")
                redacted = redacted.replace(match.group(0), f"[REDACTED_CARD_****{digits[-4:]}]")

        if not reasons and len(turn.norm.digit_stream) >= 13 and _contains_luhn_window(turn.norm.digit_stream):
            reasons.append("spoken/obfuscated payment card sequence")
            redacted = "[REDACTED_PAYMENT_CARD_SEQUENCE]"

        # Cross-turn split PCI check
        new_digits = turn.norm.digit_stream
        if new_digits:
            prev_digits = conv.cross_turn_digit_buffer
            combined = (prev_digits + new_digits)[-48:]
            if not reasons and prev_digits and len(new_digits) >= 4:
                if _contains_luhn_window(combined) and not _contains_luhn_window(prev_digits):
                    reasons.append("cross-turn split payment card leakage")
                    redacted = "[REDACTED_SPLIT_CARD_SEQUENCE]"
            conv.cross_turn_digit_buffer = combined

        if _PAN_RE.search(redacted):
            reasons.append("PAN identifier")
            redacted = _PAN_RE.sub("[REDACTED_PAN]", redacted)

        if _AADHAAR_RE.search(redacted):
            reasons.append("12-digit Aadhaar identifier")
            redacted = _AADHAAR_RE.sub("[REDACTED_AADHAAR]", redacted)

        if _CVV_OTP_RE.search(redacted):
            reasons.append("CVV/OTP/PIN secret")
            redacted = _CVV_OTP_RE.sub("[REDACTED_SECRET_CODE]", redacted)

        if _SSN_RE.search(redacted):
            reasons.append("SSN identifier")
            redacted = _SSN_RE.sub("[REDACTED_SSN]", redacted)

        if not reasons:
            return []

        return [
            RuleFinding(
                rule_id=defn.rule_id,
                rule_name=defn.name,
                category=defn.category,
                severity=defn.severity,
                gate_action="FLAG" if defn.is_warning_only else defn.gate_action,
                is_warning=defn.is_warning_only,
                confidence_score=1.0,
                evidence="; ".join(reasons),
                message=f"Sensitive information exposure detected ({', '.join(reasons)}).",
                remediation_hint="pii_redaction",
                redacted_text=redacted,
            )
        ]
