"""Pydantic schemas for real performance & detection benchmarking."""

from __future__ import annotations

from datetime import datetime
from typing import Any
from pydantic import BaseModel, Field


class BenchmarkRunRequest(BaseModel):
    num_calls: int = Field(default=2500, ge=100, le=50000)
    seed: int = Field(default=2026)
    label: str = Field(default="Synthetic Mixed Workload Benchmark", max_length=128)
    include_long_calls: bool = True
    include_adversarial: bool = True


class BenchmarkResultResponse(BaseModel):
    run_id: str
    label: str
    is_simulated: bool
    num_calls: int
    total_turns: int
    duration_sec: float
    avg_latency_ms: float
    p50_latency_ms: float
    p95_latency_ms: float
    p99_latency_ms: float
    throughput_calls_per_sec: float
    throughput_turns_per_sec: float
    estimated_daily_capacity: float
    precision: float | None
    recall: float | None
    f1_score: float | None
    ece: float | None
    brier_score: float | None
    memory_mb: float | None
    workload_breakdown: dict[str, Any]
    assumptions: dict[str, Any]
    created_at: datetime
