"""Service layer for managing configurable compliance policy rules."""

from __future__ import annotations

from sqlalchemy.orm import Session

from backend.app.core.exceptions import DuplicateCallError, RuleNotFoundError
from backend.app.models.db_models import PolicyRuleConfig
from backend.app.rules.registry import seed_default_rules
from backend.app.schemas.rules import RuleCreateRequest, RuleResponse, RuleUpdateRequest


def _to_rule_response(r: PolicyRuleConfig) -> RuleResponse:
    return RuleResponse(
        rule_id=r.rule_id,
        name=r.name,
        description=r.description,
        category=r.category,
        severity=r.severity,
        gate_action=r.gate_action,
        enabled=r.enabled,
        is_warning_only=r.is_warning_only,
        parameters=dict(r.parameters or {}),
        updated_at=r.updated_at,
    )


def list_rules(db: Session) -> list[RuleResponse]:
    seed_default_rules(db)
    rows = db.query(PolicyRuleConfig).order_by(PolicyRuleConfig.rule_id.asc()).all()
    return [_to_rule_response(r) for r in rows]


def create_rule(db: Session, payload: RuleCreateRequest) -> RuleResponse:
    seed_default_rules(db)
    if db.query(PolicyRuleConfig.id).filter(PolicyRuleConfig.rule_id == payload.rule_id).first():
        raise DuplicateCallError(f"Rule '{payload.rule_id}' already exists.")
    row = PolicyRuleConfig(**payload.model_dump())
    db.add(row)
    db.commit()
    db.refresh(row)
    return _to_rule_response(row)


def update_rule(db: Session, rule_id: str, payload: RuleUpdateRequest) -> RuleResponse:
    seed_default_rules(db)
    row = db.query(PolicyRuleConfig).filter(PolicyRuleConfig.rule_id == rule_id).first()
    if row is None:
        raise RuleNotFoundError(f"Rule '{rule_id}' not found.")

    updates = payload.model_dump(exclude_unset=True)
    for key, val in updates.items():
        setattr(row, key, val)
    db.commit()
    db.refresh(row)
    return _to_rule_response(row)
