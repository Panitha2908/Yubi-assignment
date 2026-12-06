"""Tamper-evident SHA-256 audit ledger and verification endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import desc
from sqlalchemy.orm import Session

from backend.app.audit.ledger import restore_tampered_records, simulate_tampering, verify_ledger
from backend.app.database.session import get_db
from backend.app.models.db_models import AuditLedgerEntry
from backend.app.schemas.audit import (
    LedgerEntryResponse,
    LedgerListResponse,
    LedgerVerifyResponse,
    TamperSimulationRequest,
    TamperSimulationResponse,
)

router = APIRouter(prefix="/audit", tags=["Audit Ledger"])


@router.get("/ledger", response_model=LedgerListResponse)
def get_ledger(
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
) -> LedgerListResponse:
    total = db.query(AuditLedgerEntry).count()
    rows = (
        db.query(AuditLedgerEntry)
        .order_by(desc(AuditLedgerEntry.seq))
        .offset(offset)
        .limit(limit)
        .all()
    )
    items = [
        LedgerEntryResponse(
            seq=r.seq,
            call_id=r.call_id,
            turn_id=r.turn_id,
            turn_number=r.turn_number,
            rule_ids=list(r.rule_ids or []),
            original_response=r.original_response,
            remediated_response=r.remediated_response,
            gate_action=r.gate_action,
            severity=r.severity,
            detection_timestamp=r.detection_timestamp,
            prev_hash=r.prev_hash,
            current_hash=r.current_hash,
        )
        for r in rows
    ]
    return LedgerListResponse(total=total, items=items)


@router.get("/verify", response_model=LedgerVerifyResponse)
def verify(db: Session = Depends(get_db)) -> LedgerVerifyResponse:
    return verify_ledger(db)


@router.post("/tamper-simulation", response_model=TamperSimulationResponse)
def tamper_simulation(payload: TamperSimulationRequest, db: Session = Depends(get_db)) -> TamperSimulationResponse:
    try:
        return simulate_tampering(db, payload.seq, payload.tampered_text)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.post("/restore", response_model=LedgerVerifyResponse)
def restore_ledger(db: Session = Depends(get_db)) -> LedgerVerifyResponse:
    return restore_tampered_records(db)
