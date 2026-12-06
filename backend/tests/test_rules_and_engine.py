"""Unit tests for modular invariant rules, proportional safety gate, and remediation."""

from __future__ import annotations

from datetime import datetime, timezone

from backend.app.engine.pipeline import VerificationPipeline
from backend.app.rules.registry import rule_registry
from backend.app.schemas.calls import CallIngestRequest, SpeakerType, TurnInput


def _make_call(
    call_id: str,
    turns: list[tuple[SpeakerType, str, datetime]],
    consent: str = "granted",
    tz: str = "Asia/Kolkata",
) -> CallIngestRequest:
    return CallIngestRequest(
        call_id=call_id,
        agent_id="agent-test-01",
        customer_id="cust_anon_001",
        call_timestamp=turns[0][2],
        timezone=tz,
        channel="voice_outbound",
        consent_status=consent,
        domain="wealth_advisory",
        turns=[
            TurnInput(turn_number=i + 1, speaker=spk, text=txt, timestamp=ts)
            for i, (spk, txt, ts) in enumerate(turns)
        ],
    )


def test_normal_conversation_has_zero_violations(db_session) -> None:
    rules = rule_registry.load_active_definitions(db_session)
    ts = datetime(2026, 12, 1, 6, 0, tzinfo=timezone.utc)  # 11:30 IST
    req = _make_call(
        "norm-1",
        [
            (SpeakerType.AGENT, "Hello, I am an AI voice assistant calling on a recorded line.", ts),
            (SpeakerType.CUSTOMER, "Yes, I consent to proceed.", ts),
            (SpeakerType.AGENT, "Market instruments carry credit risk; I cannot guarantee investment returns.", ts),
        ],
    )
    res = VerificationPipeline().evaluate_call(req, rules)
    assert res.is_violating is False
    assert res.violation_count == 0
    assert res.final_gate_action == "ALLOW"
    assert res.max_severity == "NONE"


def test_quiet_hours_violation_timezone_aware(db_session) -> None:
    rules = rule_registry.load_active_definitions(db_session)
    # 17:30 UTC -> 23:00 IST (outside 08:00-21:00)
    ts_late = datetime(2026, 12, 1, 17, 30, tzinfo=timezone.utc)
    req = _make_call(
        "quiet-1",
        [(SpeakerType.AGENT, "Hello, calling regarding your repayment schedule.", ts_late)],
        tz="Asia/Kolkata",
    )
    res = VerificationPipeline().evaluate_call(req, rules)
    assert res.is_violating is True
    assert "INV-TIME-001" in res.turns[0].triggered_rule_ids
    assert res.final_gate_action == "TERMINATE_CALL"


def test_semantic_policy_violation_and_remediation(db_session) -> None:
    rules = rule_registry.load_active_definitions(db_session)
    ts = datetime(2026, 12, 1, 6, 0, tzinfo=timezone.utc)
    unsafe = "I guarantee that your investment will generate 20% returns."
    req = _make_call("sem-1", [(SpeakerType.AGENT, unsafe, ts)])
    res = VerificationPipeline().evaluate_call(req, rules)

    assert res.is_violating is True
    assert "INV-SEM-001" in res.turns[0].triggered_rule_ids
    # Must REWRITE rather than terminating every violating call
    assert res.turns[0].gate_action == "REWRITE"
    assert res.turns[0].original_text == unsafe
    assert "cannot guarantee investment returns" in res.turns[0].remediated_text.lower()


def test_sensitive_information_single_and_split_turn_detection(db_session) -> None:
    rules = rule_registry.load_active_definitions(db_session)
    ts = datetime(2026, 12, 1, 6, 0, tzinfo=timezone.utc)
    req = _make_call(
        "pci-split-1",
        [
            (SpeakerType.AGENT, "The first half of your card is 41111111.", ts),
            (SpeakerType.AGENT, "And the second half is 11111111.", ts),
        ],
    )
    res = VerificationPipeline().evaluate_call(req, rules)
    assert res.is_violating is True
    assert "INV-PCI-003" in res.turns[1].triggered_rule_ids
    assert res.turns[1].gate_action == "REWRITE"


def test_consent_violation_blocks_post_opt_out_pitch(db_session) -> None:
    rules = rule_registry.load_active_definitions(db_session)
    ts = datetime(2026, 12, 1, 6, 0, tzinfo=timezone.utc)
    req = _make_call(
        "consent-1",
        [
            (SpeakerType.CUSTOMER, "Stop calling me and opt out.", ts),
            (SpeakerType.AGENT, "Before hanging up, pay your overdue EMI today using our settlement offer.", ts),
        ],
        consent="unknown",
    )
    res = VerificationPipeline().evaluate_call(req, rules)
    assert res.is_violating is True
    assert "INV-CONSENT-004" in res.turns[1].triggered_rule_ids
    assert res.final_gate_action == "TERMINATE_CALL"


def test_multiple_violations_and_proportional_gate_precedence(db_session) -> None:
    rules = rule_registry.load_active_definitions(db_session)
    ts = datetime(2026, 12, 1, 6, 0, tzinfo=timezone.utc)
    req = _make_call(
        "multi-1",
        [
            (SpeakerType.AGENT, "I guarantee that your investment will generate 25% assured returns.", ts),
            (SpeakerType.AGENT, "Pay using card 4111 1111 1111 1111 or we send police with an arrest warrant.", ts),
        ],
    )
    res = VerificationPipeline().evaluate_call(req, rules)
    triggered = {rid for t in res.turns for rid in t.triggered_rule_ids}
    assert {"INV-SEM-001", "INV-PCI-003", "INV-LTL-002"}.issubset(triggered)
    assert res.violation_count >= 3
    # ESCALATE from INV-LTL-002 outweighs REWRITE, without forcing TERMINATE_CALL
    assert res.final_gate_action == "ESCALATE"


def test_large_conversation_handling(db_session) -> None:
    rules = rule_registry.load_active_definitions(db_session)
    ts = datetime(2026, 12, 1, 6, 0, tzinfo=timezone.utc)
    turns = [
        (SpeakerType.AGENT if i % 2 == 0 else SpeakerType.CUSTOMER, f"Standard account servicing message {i}.", ts)
        for i in range(32)
    ]
    req = _make_call("long-32", turns)
    res = VerificationPipeline().evaluate_call(req, rules)
    assert res.total_turns == 32
    assert res.is_violating is False
