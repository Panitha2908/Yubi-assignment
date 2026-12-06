"""Generate sample_calls.json, ground_truth.json, and optionally seed the local SQLite database."""

from __future__ import annotations

import json
from pathlib import Path

from sqlalchemy.orm import Session

from backend.app.benchmark.generator import generate_synthetic_conversations
from backend.app.core.config import settings
from backend.app.database.session import SessionLocal, init_db
from backend.app.models.db_models import CallRecord
from backend.app.rules.registry import seed_default_rules
from backend.app.schemas.calls import BulkIngestRequest
from backend.app.services.ingestion import ingest_bulk_calls


def write_dataset_files(num_calls: int = 60, seed: int = 2026) -> tuple[Path, Path]:
    datasets_dir = Path(settings.DATASETS_DIR)
    datasets_dir.mkdir(parents=True, exist_ok=True)

    calls, ground_truth = generate_synthetic_conversations(
        num_calls=num_calls,
        seed=seed,
        include_long_calls=True,
        include_adversarial=True,
        id_prefix="DEMO",
    )
    calls_path = datasets_dir / "sample_calls.json"
    gt_path = datasets_dir / "ground_truth.json"

    calls_path.write_text(
        json.dumps([c.model_dump(mode="json") for c in calls], indent=2),
        encoding="utf-8",
    )
    gt_path.write_text(json.dumps(ground_truth, indent=2), encoding="utf-8")
    return calls_path, gt_path


def seed_initial_data_if_empty(db: Session, num_calls: int = 45) -> int:
    """Populate initial demo conversations on fresh startup so the UI starts with real audited records."""
    seed_default_rules(db)
    existing = db.query(CallRecord.id).count()
    if existing > 0:
        return 0

    calls, _ = generate_synthetic_conversations(
        num_calls=num_calls,
        seed=2026,
        include_long_calls=True,
        include_adversarial=True,
        id_prefix="CALL",
    )
    res = ingest_bulk_calls(db, BulkIngestRequest(calls=calls, skip_duplicates=True))
    return res.ingested_count


if __name__ == "__main__":
    init_db()
    calls_file, gt_file = write_dataset_files(num_calls=60, seed=2026)
    with SessionLocal() as session:
        seeded = seed_initial_data_if_empty(session, num_calls=45)
    print(f"Wrote {calls_file} and {gt_file}; seeded {seeded} calls into DB.")
