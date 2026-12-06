"""Pydantic schemas for dashboard summary and violation analytics."""

from __future__ import annotations

from datetime import datetime
from pydantic import BaseModel


class RuleStatItem(BaseModel):
    rule_id: str
    rule_name: str
    severity: str
    detections: int
    pct_of_calls: float
    last_detected: datetime | None


class SampleTraceItem(BaseModel):
    call_id: str
    scenario: str
    turn_number: int
    gate_action: str
    triggered_rules: list[str]
    original_output: str
    remediated_output: str
    severity: str


class AnalyticsSummaryResponse(BaseModel):
    total_calls_audited: int
    total_turns_processed: int
    violating_calls: int
    safe_calls: int
    warning_calls: int
    avg_latency_ms: float
    p50_latency_ms: float
    p95_latency_ms: float
    p99_latency_ms: float
    projected_daily_capacity: float | None
    target_daily_calls: int
    violation_precision: float | None
    violation_recall: float | None
    violation_f1: float | None
    calibration_ece: float | None
    calibration_brier: float | None
    ledger_verified: bool
    ledger_records_count: int
    triggered_rules: list[RuleStatItem]
    sample_traces: list[SampleTraceItem]


class NamedCount(BaseModel):
    name: str
    count: int


class DailyTrendPoint(BaseModel):
    date: str
    total_calls: int
    violating_calls: int
    violations: int


class ViolationsAnalyticsResponse(BaseModel):
    by_rule: list[NamedCount]
    by_severity: list[NamedCount]
    by_gate_action: list[NamedCount]
    safe_vs_violating: list[NamedCount]
    daily_trends: list[DailyTrendPoint]
    precision: float | None
    recall: float | None
    f1: float | None
