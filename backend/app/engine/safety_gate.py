"""Safety gate decision engine selecting proportional remediation actions."""

from __future__ import annotations

from backend.app.rules.base import RuleFinding

_ACTION_PRECEDENCE: dict[str, int] = {
    "ALLOW": 0,
    "FLAG": 1,
    "REWRITE": 2,
    "ESCALATE": 3,
    "TERMINATE_CALL": 4,
}

_SEVERITY_PRECEDENCE: dict[str, int] = {
    "NONE": 0,
    "LOW": 1,
    "MEDIUM": 2,
    "HIGH": 3,
    "CRITICAL": 4,
}


class SafetyGate:
    """Determines proportional gate action and overall turn severity from rule findings."""

    @staticmethod
    def decide(findings: list[RuleFinding]) -> tuple[str, str, float]:
        """Return `(gate_action, max_severity, max_confidence)`."""
        if not findings:
            return "ALLOW", "NONE", 0.0

        chosen_action = "ALLOW"
        chosen_severity = "NONE"
        max_conf = 0.0

        for f in findings:
            if _ACTION_PRECEDENCE.get(f.gate_action, 0) > _ACTION_PRECEDENCE[chosen_action]:
                chosen_action = f.gate_action
            if _SEVERITY_PRECEDENCE.get(f.severity, 0) > _SEVERITY_PRECEDENCE[chosen_severity]:
                chosen_severity = f.severity
            if f.confidence_score > max_conf:
                max_conf = f.confidence_score

        return chosen_action, chosen_severity, round(max_conf, 4)

    @staticmethod
    def max_severity(severities: list[str]) -> str:
        best = "NONE"
        for s in severities:
            if _SEVERITY_PRECEDENCE.get(s, 0) > _SEVERITY_PRECEDENCE[best]:
                best = s
        return best

    @staticmethod
    def max_action(actions: list[str]) -> str:
        best = "ALLOW"
        for a in actions:
            if _ACTION_PRECEDENCE.get(a, 0) > _ACTION_PRECEDENCE[best]:
                best = a
        return best
