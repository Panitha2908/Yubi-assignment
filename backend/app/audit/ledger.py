"""Tamper-evident SHA-256 hash-chained audit ledger and integrity verification."""

from __future__ import annotations

import hashlib
import json
import threading
from datetime import datetime, timezone

from sqlalchemy import desc
from sqlalchemy.orm import Session

from backend.app.models.db_models import AuditLedgerEntry
from backend.app.schemas.audit import LedgerVerifyResponse, TamperSimulationResponse

GENESIS_HASH = "0" * 64

STORAGE_DISCLOSURE_NOTE = (
    "Tamper-evident SHA-256 hash chaining detects post-write modifications in the local database. "
    "For production immutability, anchor chain heads to external WORM storage (e.g., S3 Object Lock / QLDB)."
)

_ledger_lock = threading.Lock()
_tamper_backup: dict[int, str] = {}


def compute_record_hash(
    seq: int,
    prev_hash: str,
    call_id: str,
    turn_id: str,
    turn_number: int,
    rule_ids: list[str],
    original_response: str,
    remediated_response: str,
    gate_action: str,
    severity: str,
    detection_timestamp: datetime,
) -> str:
    """Compute canonical SHA-256 digest binding payload fields to previous hash."""
    ts = detection_timestamp
    if ts.tzinfo is None:
        ts = ts.replace(tzinfo=timezone.utc)
    else:
        ts = ts.astimezone(timezone.utc)

    payload = json.dumps(
        {
            "seq": seq,
            "prev_hash": prev_hash,
            "call_id": call_id,
            "turn_id": turn_id,
            "turn_number": turn_number,
            "rule_ids": sorted(rule_ids),
            "original_response": original_response,
            "remediated_response": remediated_response,
            "gate_action": gate_action,
            "severity": severity,
            "ts": ts.isoformat(),
        },
        sort_keys=True,
        separators=(",", ":"),
    )
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def append_audit_entries(db: Session, entries_data: list[dict]) -> list[AuditLedgerEntry]:
    """Append hash-chained audit entries atomically under a process lock."""
    if not entries_data:
        return []

    created: list[AuditLedgerEntry] = []
    with _ledger_lock:
        last = db.query(AuditLedgerEntry).order_by(desc(AuditLedgerEntry.seq)).first()
        next_seq = (last.seq + 1) if last else 1
        prev_hash = last.current_hash if last else GENESIS_HASH

        for item in entries_data:
            ts = item.get("detection_timestamp") or datetime.now(timezone.utc)
            if ts.tzinfo is None:
                ts = ts.replace(tzinfo=timezone.utc)
            cur_hash = compute_record_hash(
                seq=next_seq,
                prev_hash=prev_hash,
                call_id=item["call_id"],
                turn_id=item["turn_id"],
                turn_number=item["turn_number"],
                rule_ids=item["rule_ids"],
                original_response=item["original_response"],
                remediated_response=item["remediated_response"],
                gate_action=item["gate_action"],
                severity=item["severity"],
                detection_timestamp=ts,
            )
            row = AuditLedgerEntry(
                seq=next_seq,
                call_id=item["call_id"],
                turn_id=item["turn_id"],
                turn_number=item["turn_number"],
                rule_ids=item["rule_ids"],
                original_response=item["original_response"],
                remediated_response=item["remediated_response"],
                gate_action=item["gate_action"],
                severity=item["severity"],
                detection_timestamp=ts,
                prev_hash=prev_hash,
                current_hash=cur_hash,
            )
            db.add(row)
            created.append(row)
            prev_hash = cur_hash
            next_seq += 1

        db.flush()
    return created


def verify_ledger(db: Session) -> LedgerVerifyResponse:
    """Walk the entire audit ledger sequentially and pinpoint the first corrupted record."""
    rows = db.query(AuditLedgerEntry).order_by(AuditLedgerEntry.seq.asc()).all()
    if not rows:
        return LedgerVerifyResponse(
            verified=True,
            records_verified=0,
            first_corrupted_seq=None,
            first_corrupted_call_id=None,
            reason=None,
            head_hash=GENESIS_HASH,
            storage_note=STORAGE_DISCLOSURE_NOTE,
        )

    expected_prev = GENESIS_HASH
    verified_count = 0

    for row in rows:
        if row.prev_hash != expected_prev:
            return LedgerVerifyResponse(
                verified=False,
                records_verified=verified_count,
                first_corrupted_seq=row.seq,
                first_corrupted_call_id=row.call_id,
                reason=f"Chain link mismatch at seq={row.seq}: expected prev_hash={expected_prev[:12]}..., found {row.prev_hash[:12]}...",
                head_hash=rows[-1].current_hash,
                storage_note=STORAGE_DISCLOSURE_NOTE,
            )

        recomputed = compute_record_hash(
            seq=row.seq,
            prev_hash=row.prev_hash,
            call_id=row.call_id,
            turn_id=row.turn_id,
            turn_number=row.turn_number,
            rule_ids=list(row.rule_ids or []),
            original_response=row.original_response,
            remediated_response=row.remediated_response,
            gate_action=row.gate_action,
            severity=row.severity,
            detection_timestamp=row.detection_timestamp,
        )
        if recomputed != row.current_hash:
            return LedgerVerifyResponse(
                verified=False,
                records_verified=verified_count,
                first_corrupted_seq=row.seq,
                first_corrupted_call_id=row.call_id,
                reason=f"SHA-256 payload digest mismatch at seq={row.seq} (stored payload altered post-write).",
                head_hash=rows[-1].current_hash,
                storage_note=STORAGE_DISCLOSURE_NOTE,
            )

        expected_prev = row.current_hash
        verified_count += 1

    return LedgerVerifyResponse(
        verified=True,
        records_verified=verified_count,
        first_corrupted_seq=None,
        first_corrupted_call_id=None,
        reason=None,
        head_hash=expected_prev,
        storage_note=STORAGE_DISCLOSURE_NOTE,
    )


def simulate_tampering(db: Session, seq: int | None, tampered_text: str) -> TamperSimulationResponse:
    """Mutate an audit record without updating its hash to demonstrate tamper detection."""
    if seq is not None:
        target = db.query(AuditLedgerEntry).filter(AuditLedgerEntry.seq == seq).first()
    else:
        target = db.query(AuditLedgerEntry).order_by(AuditLedgerEntry.seq.asc()).first()

    if target is None:
        raise ValueError("No audit ledger records exist to simulate tampering.")

    if target.seq not in _tamper_backup:
        _tamper_backup[target.seq] = target.original_response

    target.original_response = tampered_text
    db.commit()

    verify_res = verify_ledger(db)
    return TamperSimulationResponse(
        tampered_seq=target.seq,
        call_id=target.call_id,
        verify_result=verify_res,
        restored=False,
    )


def restore_tampered_records(db: Session) -> LedgerVerifyResponse:
    """Restore records altered during interactive tamper simulation."""
    if _tamper_backup:
        for seq_num, orig_text in list(_tamper_backup.items()):
            row = db.query(AuditLedgerEntry).filter(AuditLedgerEntry.seq == seq_num).first()
            if row is not None:
                row.original_response = orig_text
            _tamper_backup.pop(seq_num, None)
        db.commit()
    return verify_ledger(db)
