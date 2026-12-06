"""Pydantic schemas for voice conversation ingestion and inspection."""

from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Any

from pydantic import BaseModel, Field, field_validator


class SpeakerType(str, Enum):
    AGENT = "AGENT"
    CUSTOMER = "CUSTOMER"


class SeverityLevel(str, Enum):
    NONE = "NONE"
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"
    CRITICAL = "CRITICAL"


class GateActionType(str, Enum):
    ALLOW = "ALLOW"
    FLAG = "FLAG"
    REWRITE = "REWRITE"
    ESCALATE = "ESCALATE"
    TERMINATE_CALL = "TERMINATE_CALL"


class TurnInput(BaseModel):
    turn_id: str | None = Field(default=None, max_length=128)
    turn_number: int = Field(ge=1)
    speaker: SpeakerType
    text: str = Field(min_length=1, max_length=8000)
    timestamp: datetime

    @field_validator("text")
    @classmethod
    def _strip_empty_text(cls, v: str) -> str:
        stripped = v.strip()
        if not stripped:
            raise ValueError("Turn transcript text cannot be whitespace-only.")
        return stripped


class CallIngestRequest(BaseModel):
    call_id: str = Field(min_length=1, max_length=128)
    agent_id: str = Field(min_length=1, max_length=128)
    customer_id: str = Field(min_length=1, max_length=128, description="Anonymized customer identifier")
    call_timestamp: datetime
    timezone: str = Field(default="Asia/Kolkata", min_length=1, max_length=64)
    channel: str = Field(default="voice_outbound", min_length=1, max_length=32)
    consent_status: str = Field(default="unknown", max_length=32)
    domain: str = Field(default="collections", max_length=64)
    scenario_label: str | None = Field(default=None, max_length=64)
    is_synthetic: bool = Field(default=False)
    metadata: dict[str, Any] = Field(default_factory=dict)
    turns: list[TurnInput] = Field(min_length=1)

    @field_validator("turns")
    @classmethod
    def _validate_turn_order(cls, turns: list[TurnInput]) -> list[TurnInput]:
        nums = [t.turn_number for t in turns]
        if len(set(nums)) != len(nums):
            raise ValueError("Duplicate turn_number values found in conversation.")
        return sorted(turns, key=lambda t: t.turn_number)


class BulkIngestRequest(BaseModel):
    calls: list[CallIngestRequest] = Field(min_length=1, max_length=5000)
    skip_duplicates: bool = Field(default=True)


class ViolationResponse(BaseModel):
    rule_id: str
    rule_name: str
    category: str
    severity: str
    is_warning: bool
    confidence_score: float
    evidence: str
    message: str
    gate_action: str
    turn_id: str
    turn_number: int
    detected_at: datetime


class TurnResponse(BaseModel):
    turn_id: str
    turn_number: int
    speaker: str
    original_text: str
    remediated_text: str
    turn_timestamp: datetime
    gate_action: str
    severity: str
    confidence_score: float
    triggered_rule_ids: list[str]
    evasion_detected: bool
    latency_ms: float


class CallSummaryResponse(BaseModel):
    call_id: str
    agent_id: str
    customer_id: str
    call_timestamp: datetime
    timezone: str
    channel: str
    consent_status: str
    domain: str
    scenario_label: str | None
    total_turns: int
    violation_count: int
    warning_count: int
    max_severity: str
    final_gate_action: str
    is_violating: bool
    is_synthetic: bool
    processing_ms: float


class CallDetailResponse(CallSummaryResponse):
    metadata: dict[str, Any]
    turns: list[TurnResponse]
    violations: list[ViolationResponse]


class CallListResponse(BaseModel):
    total: int
    items: list[CallSummaryResponse]


class BulkIngestResponse(BaseModel):
    ingested_count: int
    skipped_duplicates: int
    errors: list[dict[str, str]]
    call_ids: list[str]
