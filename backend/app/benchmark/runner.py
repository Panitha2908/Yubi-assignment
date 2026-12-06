"""Real benchmark runner measuring latency percentiles, throughput, precision/recall/F1, and memory."""

from __future__ import annotations

import json
import math
import time
import uuid
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import psutil
from sqlalchemy import desc
from sqlalchemy.orm import Session

from backend.app.benchmark.generator import generate_synthetic_conversations
from backend.app.core.config import settings
from backend.app.engine.pipeline import VerificationPipeline
from backend.app.models.db_models import BenchmarkRun
from backend.app.rules.registry import rule_registry, seed_default_rules
from backend.app.rules.semantic import LocalSparseSemanticClassifier
from backend.app.schemas.benchmark import BenchmarkResultResponse, BenchmarkRunRequest


def _compute_ece_and_brier(y_true: list[int], y_probs: list[float], n_bins: int = 10) -> tuple[float | None, float | None]:
    if not y_true or len(y_true) != len(y_probs):
        return None, None
    yt = np.asarray(y_true, dtype=np.int32)
    yp = np.asarray(y_probs, dtype=np.float64)
    brier = float(np.mean((yp - yt) ** 2))
    ece = 0.0
    bins = np.linspace(0.0, 1.0, n_bins + 1)
    n = len(yt)
    for i in range(n_bins):
        lo, hi = bins[i], bins[i + 1]
        mask = (yp >= lo) & (yp <= hi if i == n_bins - 1 else yp < hi)
        cnt = int(np.sum(mask))
        if cnt > 0:
            ece += (cnt / n) * abs(float(np.mean(yt[mask])) - float(np.mean(yp[mask])))
    return round(ece, 6), round(brier, 6)


def _to_response(row: BenchmarkRun) -> BenchmarkResultResponse:
    return BenchmarkResultResponse(
        run_id=row.run_id,
        label=row.label,
        is_simulated=row.is_simulated,
        num_calls=row.num_calls,
        total_turns=row.total_turns,
        duration_sec=row.duration_sec,
        avg_latency_ms=row.avg_latency_ms,
        p50_latency_ms=row.p50_latency_ms,
        p95_latency_ms=row.p95_latency_ms,
        p99_latency_ms=row.p99_latency_ms,
        throughput_calls_per_sec=row.throughput_calls_per_sec,
        throughput_turns_per_sec=row.throughput_turns_per_sec,
        estimated_daily_capacity=row.estimated_daily_capacity,
        precision=row.precision,
        recall=row.recall,
        f1_score=row.f1_score,
        ece=row.ece,
        brier_score=row.brier_score,
        memory_mb=row.memory_mb,
        workload_breakdown=dict(row.workload_breakdown or {}),
        assumptions=dict(row.assumptions or {}),
        created_at=row.created_at,
    )


def run_benchmark(db: Session, req: BenchmarkRunRequest) -> BenchmarkResultResponse:
    """Execute a real synthetic benchmark against the active VerificationPipeline."""
    seed_default_rules(db)
    active_rules = rule_registry.load_active_definitions(db)
    pipeline = VerificationPipeline()
    sem_clf = LocalSparseSemanticClassifier()

    calls, ground_truth = generate_synthetic_conversations(
        num_calls=req.num_calls,
        seed=req.seed,
        include_long_calls=req.include_long_calls,
        include_adversarial=req.include_adversarial,
        id_prefix="BENCH",
    )

    proc = psutil.Process()
    mem_before_mb = proc.memory_info().rss / (1024.0 * 1024.0)

    turn_latencies: list[float] = []
    workload_counts: Counter[str] = Counter()
    tp = fp = fn = 0
    sem_y_true: list[int] = []
    sem_y_probs: list[float] = []

    t_start = time.perf_counter()
    for call_req in calls:
        gt = ground_truth[call_req.call_id]
        workload_counts[gt["scenario"]] += 1

        ev_res = pipeline.evaluate_call(call_req, active_rules)
        for t in ev_res.turns:
            turn_latencies.append(t.latency_ms)

        expected_bad = bool(gt["expected_violation"])
        predicted_bad = ev_res.is_violating
        if expected_bad and predicted_bad:
            tp += 1
        elif not expected_bad and predicted_bad:
            fp += 1
        elif expected_bad and not predicted_bad:
            fn += 1

        if gt["scenario"] in ("compliant", "long_compliant", "semantic_guarantee"):
            agent_probs = [
                sem_clf.classify(t.text).probability
                for t in call_req.turns
                if t.speaker.value == "AGENT"
            ]
            sem_y_true.append(1 if gt["scenario"] == "semantic_guarantee" else 0)
            sem_y_probs.append(max(agent_probs) if agent_probs else 0.0)

    duration_sec = max(1e-6, time.perf_counter() - t_start)
    mem_after_mb = proc.memory_info().rss / (1024.0 * 1024.0)
    total_turns = len(turn_latencies)

    lat_arr = np.asarray(turn_latencies, dtype=np.float64)
    avg_lat = float(np.mean(lat_arr)) if total_turns else 0.0
    p50_lat = float(np.percentile(lat_arr, 50)) if total_turns else 0.0
    p95_lat = float(np.percentile(lat_arr, 95)) if total_turns else 0.0
    p99_lat = float(np.percentile(lat_arr, 99)) if total_turns else 0.0

    calls_per_sec = req.num_calls / duration_sec
    turns_per_sec = total_turns / duration_sec
    est_daily = calls_per_sec * 86400.0

    precision = round(tp / (tp + fp), 4) if (tp + fp) > 0 else 1.0
    recall = round(tp / (tp + fn), 4) if (tp + fn) > 0 else 1.0
    f1 = round((2 * precision * recall) / (precision + recall), 4) if (precision + recall) > 0 else 0.0
    ece, brier = _compute_ece_and_brier(sem_y_true, sem_y_probs)

    run_id = f"bench-{datetime.now(timezone.utc).strftime('%Y%m%d%H%M%S')}-{uuid.uuid4().hex[:6]}"
    assumptions = {
        "measurement_scope": "Single-process Python verification engine throughput excluding ASR/TTS network I/O and bulk DB commits.",
        "daily_capacity_formula": "measured_calls_per_sec * 86400 seconds (linear extrapolation; production concurrency requires horizontal workers & queue partitioning).",
        "synthetic_seed": req.seed,
        "target_daily_calls": settings.TARGET_DAILY_CALLS,
    }

    row = BenchmarkRun(
        run_id=run_id,
        label=req.label,
        is_simulated=True,
        num_calls=req.num_calls,
        total_turns=total_turns,
        duration_sec=round(duration_sec, 4),
        avg_latency_ms=round(avg_lat, 4),
        p50_latency_ms=round(p50_lat, 4),
        p95_latency_ms=round(p95_lat, 4),
        p99_latency_ms=round(p99_lat, 4),
        throughput_calls_per_sec=round(calls_per_sec, 2),
        throughput_turns_per_sec=round(turns_per_sec, 2),
        estimated_daily_capacity=round(est_daily, 0),
        precision=precision,
        recall=recall,
        f1_score=f1,
        ece=ece,
        brier_score=brier,
        memory_mb=round(max(mem_after_mb, mem_before_mb), 2),
        workload_breakdown=dict(workload_counts),
        assumptions=assumptions,
    )
    db.add(row)
    db.commit()
    db.refresh(row)

    resp = _to_response(row)
    reports_dir = Path(settings.REPORTS_DIR)
    reports_dir.mkdir(parents=True, exist_ok=True)
    (reports_dir / "benchmark_results.json").write_text(
        json.dumps(resp.model_dump(mode="json"), indent=2),
        encoding="utf-8",
    )
    return resp


def list_benchmark_results(db: Session, limit: int = 20) -> list[BenchmarkResultResponse]:
    rows = db.query(BenchmarkRun).order_by(desc(BenchmarkRun.created_at), desc(BenchmarkRun.id)).limit(limit).all()
    return [_to_response(r) for r in rows]
