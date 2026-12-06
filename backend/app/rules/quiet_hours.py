"""INV-TIME-001: Configurable quiet-hours contact-time restriction rule."""

from __future__ import annotations

from datetime import timezone
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from backend.app.rules.base import BaseInvariantRule, ConversationContext, RuleDefinition, RuleFinding, TurnContext


class QuietHoursRule(BaseInvariantRule):
    """Checks whether outbound voice contact occurs outside configured local calling hours."""

    rule_id = "INV-TIME-001"

    def evaluate(
        self,
        defn: RuleDefinition,
        conv: ConversationContext,
        turn: TurnContext,
    ) -> list[RuleFinding]:
        if turn.speaker != "AGENT":
            return []

        restricted_channels = set(defn.parameters.get("channels", ["voice_outbound", "outbound"]))
        if conv.channel.lower() not in restricted_channels:
            return []

        start_hour = float(defn.parameters.get("start_hour", 8))
        end_hour = float(defn.parameters.get("end_hour", 21))

        try:
            tz = ZoneInfo(conv.timezone_name)
        except ZoneInfoNotFoundError:
            tz = timezone.utc

        ts = turn.timestamp
        if ts.tzinfo is None:
            ts = ts.replace(tzinfo=timezone.utc)
        local_dt = ts.astimezone(tz)
        local_hour = local_dt.hour + (local_dt.minute / 60.0)

        if start_hour <= local_hour < end_hour:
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
                evidence=f"{local_dt.strftime('%Y-%m-%d %H:%M %Z')} outside [{start_hour:.0f}:00, {end_hour:.0f}:00)",
                message=(
                    f"Outbound agent contact at {local_dt.strftime('%H:%M')} ({conv.timezone_name}) "
                    f"violates quiet hours [{start_hour:.0f}:00, {end_hour:.0f}:00)."
                ),
                remediation_hint="quiet_hours_termination",
            )
        ]
