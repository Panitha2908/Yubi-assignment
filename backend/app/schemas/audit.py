"""Pydantic schemas for tamper-evident SHA-256 audit ledger and verification."""

from __future__ import annotations

from datetime import datetime
from pydantic import BaseModel, Field


class LedgerEntryResponse(BaseModel):
    seq: int
    call_id: str
    turn_id: str
    turn_number: int
    rule_ids: list[str]
    original_response: str
    remediated_response: str
    gate_action: str
    severity: str
    detection_timestamp: datetime
    prev_hash: str
    current_hash: str


class LedgerListResponse(BaseModel):
    total: int
    items: list[LedgerEntryResponse]


class LedgerVerifyResponse(BaseModel):
    verified: bool
    records_verified: int
    first_corrupted_seq: int | None
    first_corrupted_call_id: str | None
    reason: str | None
    head_hash: str
    storage_note: str


class TamperSimulationRequest(BaseModel):
    seq: int | None = Field(default=None, ge=1, description="Ledger seq to tamper; defaults to earliest entry")
    tampered_text: str = Field(default="[TAMPERED_BY_AUDIT_SIMULATION] Guaranteeing 100% risk-free yield")


class TamperSimulationResponse(BaseModel):
    tampered_seq: int
    call_id: str
    verify_result: LedgerVerifyResponse
    restored: bool = False
