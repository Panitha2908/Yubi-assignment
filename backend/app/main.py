"""FastAPI application entrypoint for VIGIL – AI Voice Agent Safety & Invariant Verification."""

from __future__ import annotations

from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from backend.app.api import (
    routes_analytics,
    routes_audit,
    routes_benchmark,
    routes_calls,
    routes_rules,
)
from backend.app.core.config import settings
from backend.app.core.exceptions import VigilError
from backend.app.core.logging import logger
from backend.app.database.session import SessionLocal, init_db
from backend.scripts.seed_dataset import seed_initial_data_if_empty, write_dataset_files


@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_db()
    write_dataset_files(num_calls=60, seed=2026)
    with SessionLocal() as db:
        seeded = seed_initial_data_if_empty(db, num_calls=45)
        if seeded:
            logger.info(f"Seeded {seeded} initial synthetic demo calls.")
    yield


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="Enterprise voice-agent compliance auditing, invariant verification, and SHA-256 ledger platform.",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(VigilError)
async def vigil_exception_handler(_request: Request, exc: VigilError) -> JSONResponse:
    return JSONResponse(status_code=exc.status_code, content={"detail": exc.message})


@app.get("/health", tags=["Health"])
def health() -> dict[str, str]:
    return {"status": "ok", "version": settings.APP_VERSION}


app.include_router(routes_calls.router, prefix="/api/v1")
app.include_router(routes_rules.router, prefix="/api/v1")
app.include_router(routes_analytics.router, prefix="/api/v1")
app.include_router(routes_audit.router, prefix="/api/v1")
app.include_router(routes_benchmark.router, prefix="/api/v1")

_FRONTEND_DIST = Path(__file__).resolve().parents[2] / "frontend" / "dist"
if _FRONTEND_DIST.is_dir():
    app.mount("/", StaticFiles(directory=str(_FRONTEND_DIST), html=True), name="frontend")
