"""Analytics summary & violation breakdown API endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from backend.app.database.session import get_db
from backend.app.schemas.analytics import AnalyticsSummaryResponse, ViolationsAnalyticsResponse
from backend.app.services import analytics

router = APIRouter(prefix="/analytics", tags=["Analytics"])


@router.get("/summary", response_model=AnalyticsSummaryResponse)
def summary(db: Session = Depends(get_db)) -> AnalyticsSummaryResponse:
    return analytics.get_analytics_summary(db)


@router.get("/violations", response_model=ViolationsAnalyticsResponse)
def violations(db: Session = Depends(get_db)) -> ViolationsAnalyticsResponse:
    return analytics.get_violations_analytics(db)
