"""Pydantic schemas for configurable policy rules."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field


class RuleBase(BaseModel):
    name: str = Field(min_length=2, max_length=128)
    description: str = Field(min_length=2, max_length=1000)
    category: str = Field(min_length=2, max_length=64)
    severity: str = Field(pattern="^(LOW|MEDIUM|HIGH|CRITICAL)$")
    gate_action: str = Field(pattern="^(ALLOW|FLAG|REWRITE|ESCALATE|TERMINATE_CALL)$")
    enabled: bool = True
    is_warning_only: bool = False
    parameters: dict[str, Any] = Field(default_factory=dict)


class RuleCreateRequest(RuleBase):
    rule_id: str = Field(min_length=3, max_length=64, pattern="^[A-Z0-9_-]+$")


class RuleUpdateRequest(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=128)
    description: str | None = Field(default=None, min_length=2, max_length=1000)
    severity: str | None = Field(default=None, pattern="^(LOW|MEDIUM|HIGH|CRITICAL)$")
    gate_action: str | None = Field(default=None, pattern="^(ALLOW|FLAG|REWRITE|ESCALATE|TERMINATE_CALL)$")
    enabled: bool | None = None
    is_warning_only: bool | None = None
    parameters: dict[str, Any] | None = None


class RuleResponse(RuleBase):
    rule_id: str
    updated_at: datetime
