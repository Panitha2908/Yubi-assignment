"""Tests for benchmark engine metrics, precision/recall/F1, and concurrent ingestion."""

from __future__ import annotations

import pytest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from sqlalchemy.orm import sessionmaker

from backend.app.audit.ledger import verify_ledger
from backend.app.benchmark.runner import run_benchmark
from backend.app.database.base import Base
from backend.app.database.session import build_engine
from backend.app.rules.registry import seed_default_rules
from backend.app.schemas.benchmark import BenchmarkRunRequest
from backend.app.schemas.calls import CallIngestRequest, SpeakerType, TurnInput
from backend.app.services.ingestion import ingest_single_call


def test_benchmark_metrics_precision_recall_f1(db_session) -> None:
    res = run_benchmark(
        db_session,
        BenchmarkRunRequest(
            num_calls=300,
            seed=2026,
            label="Pytest Synthetic Evaluation",
            include_long_calls=True,
            include_adversarial=True,
        ),
    )
    assert res.num_calls == 300
    assert res.total_turns > 300
    assert res.duration_sec > 0
    assert res.p50_latency_ms <= res.p95_latency_ms <= res.p99_latency_ms
    assert res.throughput_calls_per_sec > 0
    assert res.estimated_daily_capacity == pytest.approx(res.throughput_calls_per_sec * 86400.0, rel=1e-3)
    assert res.precision is not None and res.precision >= 0.95
    assert res.recall is not None and res.recall >= 0.98
    assert res.f1_score is not None and res.f1_score >= 0.96
    assert res.ece is not None and res.ece < 0.15
    assert res.is_simulated is True


def test_concurrent_call_ingestion_preserves_ledger_integrity(tmp_path: Path) -> None:
    db_file = tmp_path / "conc_test.db"
    eng = build_engine(f"sqlite:///{db_file}")
    import backend.app.models.db_models  # noqa: F401

    Base.metadata.create_all(bind=eng)
    SessionFactory = sessionmaker(bind=eng, autoflush=False, autocommit=False, expire_on_commit=False)

    with SessionFactory() as s:
        seed_default_rules(s)

    def _worker(idx: int) -> str:
        from datetime import datetime, timezone

        ts = datetime(2026, 12, 1, 6, 0, tzinfo=timezone.utc)
        req = CallIngestRequest(
            call_id=f"CONC-{idx:03d}",
            agent_id="agent-c",
            customer_id=f"cust_{idx}",
            call_timestamp=ts,
            consent_status="granted",
            turns=[
                TurnInput(
                    turn_number=1,
                    speaker=SpeakerType.AGENT,
                    text="Hello, I am an AI voice assistant calling on a recorded line.",
                    timestamp=ts,
                )
            ],
        )
        with SessionFactory() as session:
            out = ingest_single_call(session, req)
            return out.call_id

    with ThreadPoolExecutor(max_workers=4) as pool:
        ids = list(pool.map(_worker, range(20)))

    assert len(ids) == 20
    with SessionFactory() as s:
        ver = verify_ledger(s)
        assert ver.verified is True
        assert ver.records_verified == 20

    eng.dispose()
