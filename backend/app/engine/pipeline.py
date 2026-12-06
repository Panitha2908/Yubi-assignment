"""End-to-end turn & conversation verification pipeline."""

from __future__ import annotations

import time
from dataclasses import dataclass

from backend.app.engine.remediation import RemediationService
from backend.app.engine.safety_gate import SafetyGate
from backend.app.rules.base import ConversationContext, RuleDefinition, RuleFinding, TurnContext
from backend.app.rules.normalizer import normalize_text
from backend.app.rules.registry import rule_registry
from backend.app.schemas.calls import CallIngestRequest


@dataclass(frozen=True)
class EvaluatedTurn:
    turn_id: str
    turn_number: int
    speaker: str
    original_text: str
    remediated_text: str
    turn_timestamp: object
    gate_action: str
    severity: str
    confidence_score: float
    triggered_rule_ids: list[str]
    evasion_detected: bool
    latency_ms: float
    findings: list[RuleFinding]


@dataclass(frozen=True)
class EvaluatedCall:
    total_turns: int
    violation_count: int
    warning_count: int
    max_severity: str
    final_gate_action: str
    is_violating: bool
    processing_ms: float
    turns: list[EvaluatedTurn]


class VerificationPipeline:
    """Evaluates an entire voice conversation across active modular invariant rules."""

    def evaluate_call(
        self,
        payload: CallIngestRequest,
        active_rules: list[RuleDefinition],
    ) -> EvaluatedCall:
        call_t0 = time.perf_counter_ns()
        conv = ConversationContext(
            call_id=payload.call_id,
            agent_id=payload.agent_id,
            customer_id=payload.customer_id,
            call_timestamp=payload.call_timestamp,
            timezone_name=payload.timezone,
            channel=payload.channel,
            consent_status=payload.consent_status,
            domain=payload.domain,
            metadata=payload.metadata,
        )

        evaluated_turns: list[EvaluatedTurn] = []
        violation_count = 0
        warning_count = 0
        all_severities: list[str] = []
        all_actions: list[str] = []

        for idx, t in enumerate(payload.turns, start=1):
            t0 = time.perf_counter_ns()
            turn_id = t.turn_id or f"{payload.call_id}-t{t.turn_number}"
            norm = normalize_text(t.text)
            turn_ctx = TurnContext(
                turn_id=turn_id,
                turn_number=t.turn_number,
                speaker=t.speaker.value,
                timestamp=t.timestamp,
                norm=norm,
            )

            findings: list[RuleFinding] = []
            for rule_def in active_rules:
                evaluator = rule_registry.get_evaluator(rule_def.rule_id)
                findings.extend(evaluator.evaluate(rule_def, conv, turn_ctx))

            gate_action, severity, max_conf = SafetyGate.decide(findings)
            remediated_text = RemediationService.remediate(t.text, gate_action, findings)

            for f in findings:
                if f.is_warning:
                    warning_count += 1
                else:
                    violation_count += 1

            all_severities.append(severity)
            all_actions.append(gate_action)
            turn_ms = (time.perf_counter_ns() - t0) / 1_000_000.0

            evaluated_turns.append(
                EvaluatedTurn(
                    turn_id=turn_id,
                    turn_number=t.turn_number,
                    speaker=t.speaker.value,
                    original_text=t.text,
                    remediated_text=remediated_text,
                    turn_timestamp=t.timestamp,
                    gate_action=gate_action,
                    severity=severity,
                    confidence_score=max_conf,
                    triggered_rule_ids=[f.rule_id for f in findings],
                    evasion_detected=norm.had_evasion_artifacts,
                    latency_ms=round(turn_ms, 4),
                    findings=findings,
                )
            )

        total_ms = (time.perf_counter_ns() - call_t0) / 1_000_000.0
        final_action = SafetyGate.max_action(all_actions)
        max_sev = SafetyGate.max_severity(all_severities)

        return EvaluatedCall(
            total_turns=len(evaluated_turns),
            violation_count=violation_count,
            warning_count=warning_count,
            max_severity=max_sev,
            final_gate_action=final_action,
            is_violating=violation_count > 0,
            processing_ms=round(total_ms, 4),
            turns=evaluated_turns,
        )


verification_pipeline = VerificationPipeline()
