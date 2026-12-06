"""Abstract base classes, conversation evaluation context, and rule findings."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any

from backend.app.rules.normalizer import NormalizedText


@dataclass
class ConversationContext:
    """Mutable per-call state maintained strictly inside a single conversation audit."""

    call_id: str
    agent_id: str
    customer_id: str
    call_timestamp: datetime
    timezone_name: str
    channel: str
    consent_status: str
    domain: str
    metadata: dict[str, Any] = field(default_factory=dict)
    consent_granted: bool = False
    consent_revoked: bool = False
    kyc_verified: bool = False
    handoff_requested: bool = False
    cross_turn_digit_buffer: str = ""

    def __post_init__(self) -> None:
        status = self.consent_status.lower()
        if status in ("granted", "yes", "opted_in"):
            self.consent_granted = True
        elif status in ("revoked", "denied", "dnc", "opted_out"):
            self.consent_revoked = True


@dataclass(frozen=True)
class TurnContext:
    """Normalized turn payload supplied to each policy rule."""

    turn_id: str
    turn_number: int
    speaker: str
    timestamp: datetime
    norm: NormalizedText


@dataclass(frozen=True)
class RuleFinding:
    """Structured finding produced by an invariant rule."""

    rule_id: str
    rule_name: str
    category: str
    severity: str
    gate_action: str
    is_warning: bool
    confidence_score: float
    evidence: str
    message: str
    remediation_hint: str | None = None
    redacted_text: str | None = None


@dataclass(frozen=True)
class RuleDefinition:
    """Runtime configuration snapshot loaded from PolicyRuleConfig."""

    rule_id: str
    name: str
    description: str
    category: str
    severity: str
    gate_action: str
    enabled: bool
    is_warning_only: bool
    parameters: dict[str, Any]


class BaseInvariantRule(ABC):
    """Contract for modular, single-responsibility compliance & invariant rules."""

    rule_id: str

    @abstractmethod
    def evaluate(
        self,
        defn: RuleDefinition,
        conv: ConversationContext,
        turn: TurnContext,
    ) -> list[RuleFinding]:
        """Evaluate one conversation turn and return zero or more findings."""
