"""Benchmark execution and results API endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from backend.app.benchmark.runner import list_benchmark_results, run_benchmark
from backend.app.database.session import get_db
from backend.app.schemas.benchmark import BenchmarkResultResponse, BenchmarkRunRequest

router = APIRouter(prefix="/benchmark", tags=["Benchmark"])


@router.post("/run", response_model=BenchmarkResultResponse, status_code=201)
def execute_benchmark(payload: BenchmarkRunRequest, db: Session = Depends(get_db)) -> BenchmarkResultResponse:
    return run_benchmark(db, payload)


@router.get("/results", response_model=list[BenchmarkResultResponse])
def get_results(limit: int = Query(default=20, ge=1, le=100), db: Session = Depends(get_db)) -> list[BenchmarkResultResponse]:
    return list_benchmark_results(db, limit=limit)
