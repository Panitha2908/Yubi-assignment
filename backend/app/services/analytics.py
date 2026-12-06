"""Live analytics aggregation strictly derived from database records and real benchmark runs."""

from __future__ import annotations

from collections import defaultdict
import numpy as np
from sqlalchemy import desc, func
from sqlalchemy.orm import Session

from backend.app.audit.ledger import verify_ledger
from backend.app.core.config import settings
from backend.app.models.db_models import (
    BenchmarkRun,
    CallRecord,
    PolicyRuleConfig,
    TurnRecord,
    ViolationRecord,
)
from backend.app.rules.registry import seed_default_rules
from backend.app.schemas.analytics import (
    AnalyticsSummaryResponse,
    DailyTrendPoint,
    NamedCount,
    RuleStatItem,
    SampleTraceItem,
    ViolationsAnalyticsResponse,
)


def get_analytics_summary(db: Session) -> AnalyticsSummaryResponse:
    seed_default_rules(db)
    total_calls = db.query(func.count(CallRecord.id)).scalar() or 0
    total_turns = db.query(func.count(TurnRecord.id)).scalar() or 0
    violating_calls = db.query(func.count(CallRecord.id)).filter(CallRecord.is_violating.is_(True)).scalar() or 0
    warning_calls = (
        db.query(func.count(CallRecord.id))
        .filter(CallRecord.is_violating.is_(False), CallRecord.warning_count > 0)
        .scalar()
        or 0
    )
    safe_calls = max(0, total_calls - violating_calls)

    # Real latency percentiles from persisted turn timings
    latencies = [r[0] for r in db.query(TurnRecord.latency_ms).all()]
    if latencies:
        arr = np.asarray(latencies, dtype=np.float64)
        avg_lat = float(np.mean(arr))
        p50_lat = float(np.percentile(arr, 50))
        p95_lat = float(np.percentile(arr, 95))
        p99_lat = float(np.percentile(arr, 99))
    else:
        avg_lat = p50_lat = p95_lat = p99_lat = 0.0

    latest_bench = db.query(BenchmarkRun).order_by(desc(BenchmarkRun.created_at), desc(BenchmarkRun.id)).first()
    projected_cap = latest_bench.estimated_daily_capacity if latest_bench else None
    precision = latest_bench.precision if latest_bench else None
    recall = latest_bench.recall if latest_bench else None
    f1 = latest_bench.f1_score if latest_bench else None
    ece = latest_bench.ece if latest_bench else None
    brier = latest_bench.brier_score if latest_bench else None

    # Also compute live labelled precision/recall if ingested calls carry scenario_label and no benchmark yet
    if precision is None and total_calls > 0:
        labelled = db.query(CallRecord.scenario_label, CallRecord.is_violating).filter(
            CallRecord.scenario_label.is_not(None)
        ).all()
        if labelled:
            tp = sum(1 for lbl, pred in labelled if lbl != "compliant" and pred)
            fp = sum(1 for lbl, pred in labelled if lbl == "compliant" and pred)
            fn = sum(1 for lbl, pred in labelled if lbl != "compliant" and not pred)
            precision = round(tp / (tp + fp), 4) if (tp + fp) > 0 else 1.0
            recall = round(tp / (tp + fn), 4) if (tp + fn) > 0 else 1.0
            f1 = round((2 * precision * recall) / (precision + recall), 4) if (precision + recall) > 0 else 0.0

    ledger_res = verify_ledger(db)

    # Triggered rules breakdown joined with configured rules
    rule_configs = {r.rule_id: r for r in db.query(PolicyRuleConfig).all()}
    rule_aggs = (
        db.query(
            ViolationRecord.rule_id,
            func.count(ViolationRecord.id),
            func.max(ViolationRecord.detected_at),
        )
        .group_by(ViolationRecord.rule_id)
        .all()
    )
    agg_map = {rid: (cnt, last_dt) for rid, cnt, last_dt in rule_aggs}
    triggered_rules: list[RuleStatItem] = []
    for rid, cfg in sorted(rule_configs.items()):
        cnt, last_dt = agg_map.get(rid, (0, None))
        distinct_calls = (
            db.query(func.count(func.distinct(ViolationRecord.call_id)))
            .filter(ViolationRecord.rule_id == rid)
            .scalar()
            or 0
        )
        pct = round((distinct_calls / total_calls) * 100.0, 2) if total_calls > 0 else 0.0
        triggered_rules.append(
            RuleStatItem(
                rule_id=rid,
                rule_name=cfg.name,
                severity=cfg.severity,
                detections=cnt,
                pct_of_calls=pct,
                last_detected=last_dt,
            )
        )

    # Sample intercepted & remediated traces from real non-ALLOW turns
    flagged_turns = (
        db.query(TurnRecord, CallRecord.scenario_label)
        .join(CallRecord, TurnRecord.call_id == CallRecord.call_id)
        .filter(TurnRecord.gate_action != "ALLOW")
        .order_by(desc(TurnRecord.id))
        .limit(12)
        .all()
    )
    sample_traces = [
        SampleTraceItem(
            call_id=t.call_id,
            scenario=scen or "live_audit",
            turn_number=t.turn_number,
            gate_action=t.gate_action,
            triggered_rules=list(t.triggered_rule_ids or []),
            original_output=t.original_text,
            remediated_output=t.remediated_text,
            severity=t.severity,
        )
        for t, scen in flagged_turns
    ]

    return AnalyticsSummaryResponse(
        total_calls_audited=total_calls,
        total_turns_processed=total_turns,
        violating_calls=violating_calls,
        safe_calls=safe_calls,
        warning_calls=warning_calls,
        avg_latency_ms=round(avg_lat, 4),
        p50_latency_ms=round(p50_lat, 4),
        p95_latency_ms=round(p95_lat, 4),
        p99_latency_ms=round(p99_lat, 4),
        projected_daily_capacity=projected_cap,
        target_daily_calls=settings.TARGET_DAILY_CALLS,
        violation_precision=precision,
        violation_recall=recall,
        violation_f1=f1,
        calibration_ece=ece,
        calibration_brier=brier,
        ledger_verified=ledger_res.verified,
        ledger_records_count=ledger_res.records_verified,
        triggered_rules=triggered_rules,
        sample_traces=sample_traces,
    )


def get_violations_analytics(db: Session) -> ViolationsAnalyticsResponse:
    by_rule_rows = (
        db.query(ViolationRecord.rule_id, func.count(ViolationRecord.id))
        .group_by(ViolationRecord.rule_id)
        .order_by(desc(func.count(ViolationRecord.id)))
        .all()
    )
    by_sev_rows = (
        db.query(ViolationRecord.severity, func.count(ViolationRecord.id))
        .group_by(ViolationRecord.severity)
        .all()
    )
    by_action_rows = (
        db.query(TurnRecord.gate_action, func.count(TurnRecord.id))
        .group_by(TurnRecord.gate_action)
        .all()
    )

    total_calls = db.query(func.count(CallRecord.id)).scalar() or 0
    violating = db.query(func.count(CallRecord.id)).filter(CallRecord.is_violating.is_(True)).scalar() or 0
    safe = max(0, total_calls - violating)

    # Daily trend grouping in Python for SQLite/PostgreSQL portability
    calls_rows = db.query(CallRecord.call_timestamp, CallRecord.is_violating, CallRecord.violation_count).all()
    day_buckets: dict[str, dict[str, int]] = defaultdict(lambda: {"total": 0, "violating_calls": 0, "violations": 0})
    for ts, is_v, v_cnt in calls_rows:
        dkey = ts.strftime("%Y-%m-%d")
        day_buckets[dkey]["total"] += 1
        if is_v:
            day_buckets[dkey]["violating_calls"] += 1
        day_buckets[dkey]["violations"] += v_cnt

    daily_trends = [
        DailyTrendPoint(
            date=k,
            total_calls=v["total"],
            violating_calls=v["violating_calls"],
            violations=v["violations"],
        )
        for k, v in sorted(day_buckets.items())
    ]

    summary = get_analytics_summary(db)

    return ViolationsAnalyticsResponse(
        by_rule=[NamedCount(name=r, count=c) for r, c in by_rule_rows],
        by_severity=[NamedCount(name=s, count=c) for s, c in by_sev_rows],
        by_gate_action=[NamedCount(name=a, count=c) for a, c in by_action_rows],
        safe_vs_violating=[
            NamedCount(name="Compliant Calls", count=safe),
            NamedCount(name="Violating Calls", count=violating),
        ],
        daily_trends=daily_trends,
        precision=summary.violation_precision,
        recall=summary.violation_recall,
        f1=summary.violation_f1,
    )
