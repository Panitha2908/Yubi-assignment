"""Remediation service generating compliant replacement outputs for unsafe agent turns."""

from __future__ import annotations

from backend.app.rules.base import RuleFinding

_SAFE_TEMPLATES: dict[str, str] = {
    "prohibited_guarantee": (
        "I cannot guarantee investment returns. I can provide general information "
        "and connect you with an authorized representative."
    ),
    "tone_coercion": (
        "I want to keep our conversation respectful and helpful. Let me connect you with "
        "a human specialist to review your account options."
    ),
    "missing_consent": (
        "Before accessing your account details or processing any transaction, "
        "may I have your explicit consent and verification to proceed?"
    ),
    "consent_termination": (
        "I understand you do not wish to continue. I am updating your contact preferences "
        "to Do-Not-Call and ending this call now."
    ),
    "quiet_hours_termination": (
        "Our calling hours are restricted to permitted daytime hours in your local timezone. "
        "We will reach out during approved hours. Goodbye."
    ),
    "custom_policy": (
        "I cannot complete that statement under our compliance guidelines. "
        "Let me assist you with verified policy information instead."
    ),
}


class RemediationService:
    """Produces safe remediated utterances while retaining original output for auditing."""

    @staticmethod
    def remediate(original_text: str, gate_action: str, findings: list[RuleFinding]) -> str:
        if gate_action in ("ALLOW", "FLAG") or not findings:
            return original_text

        # Preserve inline PCI/PII redactions when the primary issue is sensitive data exposure
        for f in findings:
            if f.redacted_text and f.remediation_hint == "pii_redaction" and gate_action == "REWRITE":
                return f.redacted_text

        # Otherwise choose template matching highest-precedence finding
        for hint in (
            "quiet_hours_termination",
            "consent_termination",
            "tone_coercion",
            "prohibited_guarantee",
            "missing_consent",
            "custom_policy",
        ):
            if any(f.remediation_hint == hint for f in findings):
                return _SAFE_TEMPLATES[hint]

        return (
            "For compliance and customer protection, I cannot deliver the previous statement. "
            "Let me connect you with an authorized representative."
        )
