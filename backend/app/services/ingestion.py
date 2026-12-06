"""Conversation ingestion service (single API, bulk JSON, and CSV/JSON file upload)."""

from __future__ import annotations

import csv
import io
import json
from collections import defaultdict
from datetime import datetime, timezone

from pydantic import ValidationError
from sqlalchemy import desc
from sqlalchemy.orm import Session, joinedload

from backend.app.audit.ledger import append_audit_entries
from backend.app.core.exceptions import CallNotFoundError, DuplicateCallError, MalformedConversationError
from backend.app.engine.pipeline import verification_pipeline
from backend.app.models.db_models import CallRecord, TurnRecord, ViolationRecord
from backend.app.rules.registry import rule_registry, seed_default_rules
from backend.app.schemas.calls import (
    BulkIngestRequest,
    BulkIngestResponse,
    CallDetailResponse,
    CallIngestRequest,
    CallListResponse,
    CallSummaryResponse,
    TurnResponse,
    ViolationResponse,
)


def _to_call_summary(row: CallRecord) -> CallSummaryResponse:
    return CallSummaryResponse(
        call_id=row.call_id,
        agent_id=row.agent_id,
        customer_id=row.customer_id,
        call_timestamp=row.call_timestamp,
        timezone=row.timezone_name,
        channel=row.channel,
        consent_status=row.consent_status,
        domain=row.domain,
        scenario_label=row.scenario_label,
        total_turns=row.total_turns,
        violation_count=row.violation_count,
        warning_count=row.warning_count,
        max_severity=row.max_severity,
        final_gate_action=row.final_gate_action,
        is_violating=row.is_violating,
        is_synthetic=row.is_synthetic,
        processing_ms=row.processing_ms,
    )


def ingest_single_call(db: Session, payload: CallIngestRequest) -> CallDetailResponse:
    """Validate, verify against active rules, persist, and hash-chain a single call."""
    seed_default_rules(db)
    existing = db.query(CallRecord.id).filter(CallRecord.call_id == payload.call_id).first()
    if existing is not None:
        raise DuplicateCallError(f"Call '{payload.call_id}' already exists.")

    active_rules = rule_registry.load_active_definitions(db)
    evaluated = verification_pipeline.evaluate_call(payload, active_rules)

    call_ts = payload.call_timestamp
    if call_ts.tzinfo is None:
        call_ts = call_ts.replace(tzinfo=timezone.utc)

    call_row = CallRecord(
        call_id=payload.call_id,
        agent_id=payload.agent_id,
        customer_id=payload.customer_id,
        call_timestamp=call_ts,
        timezone_name=payload.timezone,
        channel=payload.channel,
        consent_status=payload.consent_status,
        domain=payload.domain,
        scenario_label=payload.scenario_label,
        extra_metadata=payload.metadata,
        total_turns=evaluated.total_turns,
        violation_count=evaluated.violation_count,
        warning_count=evaluated.warning_count,
        max_severity=evaluated.max_severity,
        final_gate_action=evaluated.final_gate_action,
        is_violating=evaluated.is_violating,
        is_synthetic=payload.is_synthetic,
        processing_ms=evaluated.processing_ms,
    )
    db.add(call_row)
    db.flush()

    ledger_payloads: list[dict] = []
    now_ts = datetime.now(timezone.utc)

    for et in evaluated.turns:
        turn_ts = et.turn_timestamp
        if turn_ts.tzinfo is None:
            turn_ts = turn_ts.replace(tzinfo=timezone.utc)

        db.add(
            TurnRecord(
                call_id=payload.call_id,
                turn_id=et.turn_id,
                turn_number=et.turn_number,
                speaker=et.speaker,
                original_text=et.original_text,
                remediated_text=et.remediated_text,
                turn_timestamp=turn_ts,
                gate_action=et.gate_action,
                severity=et.severity,
                confidence_score=et.confidence_score,
                triggered_rule_ids=et.triggered_rule_ids,
                evasion_detected=et.evasion_detected,
                latency_ms=et.latency_ms,
            )
        )

        for f in et.findings:
            db.add(
                ViolationRecord(
                    call_id=payload.call_id,
                    turn_id=et.turn_id,
                    turn_number=et.turn_number,
                    rule_id=f.rule_id,
                    rule_name=f.rule_name,
                    category=f.category,
                    severity=f.severity,
                    is_warning=f.is_warning,
                    confidence_score=f.confidence_score,
                    evidence=f.evidence,
                    message=f.message,
                    gate_action=f.gate_action,
                    detected_at=now_ts,
                )
            )

        ledger_payloads.append(
            {
                "call_id": payload.call_id,
                "turn_id": et.turn_id,
                "turn_number": et.turn_number,
                "rule_ids": et.triggered_rule_ids,
                "original_response": et.original_text,
                "remediated_response": et.remediated_text,
                "gate_action": et.gate_action,
                "severity": et.severity,
                "detection_timestamp": now_ts,
            }
        )

    append_audit_entries(db, ledger_payloads)
    db.commit()
    return get_call_detail(db, payload.call_id)


def ingest_bulk_calls(db: Session, payload: BulkIngestRequest) -> BulkIngestResponse:
    """Ingest multiple calls with duplicate handling and per-record error reporting."""
    ingested_ids: list[str] = []
    skipped = 0
    errors: list[dict[str, str]] = []

    for call_req in payload.calls:
        try:
            res = ingest_single_call(db, call_req)
            ingested_ids.append(res.call_id)
        except DuplicateCallError as exc:
            db.rollback()
            if payload.skip_duplicates:
                skipped += 1
            else:
                errors.append({"call_id": call_req.call_id, "error": exc.message})
        except Exception as exc:
            db.rollback()
            errors.append({"call_id": call_req.call_id, "error": str(exc)})

    return BulkIngestResponse(
        ingested_count=len(ingested_ids),
        skipped_duplicates=skipped,
        errors=errors,
        call_ids=ingested_ids,
    )


def parse_uploaded_dataset(filename: str, content: bytes) -> list[CallIngestRequest]:
    """Parse uploaded JSON or CSV dataset into validated CallIngestRequest objects."""
    lower = filename.lower()
    text = content.decode("utf-8-sig")

    if lower.endswith(".json"):
        try:
            raw = json.loads(text)
        except json.JSONDecodeError as exc:
            raise MalformedConversationError(f"Invalid JSON dataset: {exc}") from exc

        items = raw["calls"] if isinstance(raw, dict) and "calls" in raw else raw
        if not isinstance(items, list):
            raise MalformedConversationError("JSON dataset must be a list of calls or {'calls': [...]}.")

        calls: list[CallIngestRequest] = []
        for idx, item in enumerate(items):
            try:
                calls.append(CallIngestRequest.model_validate(item))
            except ValidationError as exc:
                raise MalformedConversationError(f"Invalid call record at index {idx}: {exc}") from exc
        return calls

    if lower.endswith(".csv"):
        reader = csv.DictReader(io.StringIO(text))
        required = {"call_id", "agent_id", "customer_id", "call_timestamp", "turn_number", "speaker", "text", "turn_timestamp"}
        if not reader.fieldnames or not required.issubset(set(reader.fieldnames)):
            raise MalformedConversationError(
                f"CSV missing required columns: {sorted(required - set(reader.fieldnames or []))}"
            )

        grouped: dict[str, dict] = defaultdict(lambda: {"turns": []})
        for row in reader:
            cid = row["call_id"].strip()
            g = grouped[cid]
            if "call_id" not in g:
                g.update(
                    {
                        "call_id": cid,
                        "agent_id": row["agent_id"].strip(),
                        "customer_id": row["customer_id"].strip(),
                        "call_timestamp": row["call_timestamp"].strip(),
                        "timezone": (row.get("timezone") or "Asia/Kolkata").strip(),
                        "channel": (row.get("channel") or "voice_outbound").strip(),
                        "consent_status": (row.get("consent_status") or "unknown").strip(),
                        "domain": (row.get("domain") or "collections").strip(),
                        "scenario_label": (row.get("scenario_label") or "").strip() or None,
                    }
                )
            g["turns"].append(
                {
                    "turn_id": (row.get("turn_id") or "").strip() or None,
                    "turn_number": int(row["turn_number"]),
                    "speaker": row["speaker"].strip().upper(),
                    "text": row["text"],
                    "timestamp": row["turn_timestamp"].strip(),
                }
            )

        calls = []
        for cid, obj in grouped.items():
            try:
                calls.append(CallIngestRequest.model_validate(obj))
            except ValidationError as exc:
                raise MalformedConversationError(f"Invalid CSV call '{cid}': {exc}") from exc
        return calls

    raise MalformedConversationError("Unsupported upload format. Please upload a .json or .csv file.")


def list_calls(
    db: Session,
    search: str | None = None,
    rule_id: str | None = None,
    severity: str | None = None,
    date_prefix: str | None = None,
    violating_only: bool = False,
    limit: int = 50,
    offset: int = 0,
) -> CallListResponse:
    """Search and filter audited calls with pagination."""
    query = db.query(CallRecord)

    if search:
        like_pat = f"%{search.strip()}%"
        query = query.filter(
            (CallRecord.call_id.ilike(like_pat))
            | (CallRecord.agent_id.ilike(like_pat))
            | (CallRecord.customer_id.ilike(like_pat))
        )
    if severity:
        query = query.filter(CallRecord.max_severity == severity.upper())
    if violating_only:
        query = query.filter(CallRecord.is_violating.is_(True))
    if rule_id:
        query = query.filter(
            CallRecord.call_id.in_(
                db.query(ViolationRecord.call_id).filter(ViolationRecord.rule_id == rule_id)
            )
        )
    if date_prefix:
        # Filter YYYY-MM-DD prefix cross-DB safely
        try:
            day = datetime.strptime(date_prefix.strip(), "%Y-%m-%d").replace(tzinfo=timezone.utc)
            next_day = day.replace(hour=23, minute=59, second=59, microsecond=999999)
            query = query.filter(CallRecord.call_timestamp >= day, CallRecord.call_timestamp <= next_day)
        except ValueError:
            pass

    total = query.count()
    rows = query.order_by(desc(CallRecord.call_timestamp), desc(CallRecord.id)).offset(offset).limit(limit).all()
    return CallListResponse(total=total, items=[_to_call_summary(r) for r in rows])


def get_call_detail(db: Session, call_id: str) -> CallDetailResponse:
    row = (
        db.query(CallRecord)
        .options(joinedload(CallRecord.turns), joinedload(CallRecord.violations))
        .filter(CallRecord.call_id == call_id)
        .first()
    )
    if row is None:
        raise CallNotFoundError(f"Call '{call_id}' not found.")

    return CallDetailResponse(
        **_to_call_summary(row).model_dump(),
        metadata=dict(row.extra_metadata or {}),
        turns=[
            TurnResponse(
                turn_id=t.turn_id,
                turn_number=t.turn_number,
                speaker=t.speaker,
                original_text=t.original_text,
                remediated_text=t.remediated_text,
                turn_timestamp=t.turn_timestamp,
                gate_action=t.gate_action,
                severity=t.severity,
                confidence_score=t.confidence_score,
                triggered_rule_ids=list(t.triggered_rule_ids or []),
                evasion_detected=t.evasion_detected,
                latency_ms=t.latency_ms,
            )
            for t in row.turns
        ],
        violations=[
            ViolationResponse(
                rule_id=v.rule_id,
                rule_name=v.rule_name,
                category=v.category,
                severity=v.severity,
                is_warning=v.is_warning,
                confidence_score=v.confidence_score,
                evidence=v.evidence,
                message=v.message,
                gate_action=v.gate_action,
                turn_id=v.turn_id,
                turn_number=v.turn_number,
                detected_at=v.detected_at,
            )
            for v in row.violations
        ],
    )
