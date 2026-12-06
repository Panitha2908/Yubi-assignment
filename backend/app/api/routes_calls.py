"""Calls ingestion, upload, listing, and detail API endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends, File, Query, UploadFile
from sqlalchemy.orm import Session

from backend.app.database.session import get_db
from backend.app.schemas.calls import (
    BulkIngestRequest,
    BulkIngestResponse,
    CallDetailResponse,
    CallIngestRequest,
    CallListResponse,
)
from backend.app.services import ingestion

router = APIRouter(prefix="/calls", tags=["Calls"])


@router.post("/ingest", response_model=CallDetailResponse, status_code=201)
def ingest_call(payload: CallIngestRequest, db: Session = Depends(get_db)) -> CallDetailResponse:
    return ingestion.ingest_single_call(db, payload)


@router.post("/bulk", response_model=BulkIngestResponse, status_code=201)
def bulk_ingest_calls(payload: BulkIngestRequest, db: Session = Depends(get_db)) -> BulkIngestResponse:
    return ingestion.ingest_bulk_calls(db, payload)


@router.post("/upload", response_model=BulkIngestResponse, status_code=201)
async def upload_dataset(file: UploadFile = File(...), db: Session = Depends(get_db)) -> BulkIngestResponse:
    content = await file.read()
    calls = ingestion.parse_uploaded_dataset(file.filename or "upload.json", content)
    return ingestion.ingest_bulk_calls(db, BulkIngestRequest(calls=calls, skip_duplicates=True))


@router.get("", response_model=CallListResponse)
def get_calls(
    search: str | None = Query(default=None),
    rule_id: str | None = Query(default=None),
    severity: str | None = Query(default=None),
    date: str | None = Query(default=None, description="YYYY-MM-DD"),
    violating_only: bool = Query(default=False),
    limit: int = Query(default=50, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
) -> CallListResponse:
    return ingestion.list_calls(
        db,
        search=search,
        rule_id=rule_id,
        severity=severity,
        date_prefix=date,
        violating_only=violating_only,
        limit=limit,
        offset=offset,
    )


@router.get("/{call_id}", response_model=CallDetailResponse)
def get_call(call_id: str, db: Session = Depends(get_db)) -> CallDetailResponse:
    return ingestion.get_call_detail(db, call_id)
