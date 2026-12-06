"""Configurable policy rules API endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from backend.app.database.session import get_db
from backend.app.schemas.rules import RuleCreateRequest, RuleResponse, RuleUpdateRequest
from backend.app.services import rules_service

router = APIRouter(prefix="/rules", tags=["Policy Rules"])


@router.get("", response_model=list[RuleResponse])
def get_rules(db: Session = Depends(get_db)) -> list[RuleResponse]:
    return rules_service.list_rules(db)


@router.post("", response_model=RuleResponse, status_code=201)
def create_rule(payload: RuleCreateRequest, db: Session = Depends(get_db)) -> RuleResponse:
    return rules_service.create_rule(db, payload)


@router.put("/{rule_id}", response_model=RuleResponse)
def update_rule(rule_id: str, payload: RuleUpdateRequest, db: Session = Depends(get_db)) -> RuleResponse:
    return rules_service.update_rule(db, rule_id, payload)
