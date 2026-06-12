"""
Pydantic v2 schemas for request validation and response serialisation.
Kept separate from models.py so the DB layer stays dependency-free.
"""
from __future__ import annotations
import re
from typing import Literal, Optional

from pydantic import BaseModel, Field, field_validator, model_validator


# ── Feature Flags ────────────────────────────────────────────────────────────

class FlagCreate(BaseModel):
    name: str = Field(
        ...,
        min_length=2,
        max_length=100,
        examples=["new_checkout_flow"],
        description="Lowercase slug (letters, digits, underscores only)",
    )
    enabled: bool = False
    rule_type: Literal["everyone", "group", "percentage"] = "everyone"
    rule_value: Optional[str] = None

    @field_validator("name")
    @classmethod
    def name_must_be_slug(cls, v: str) -> str:
        if not re.match(r"^[a-z0-9_]+$", v):
            raise ValueError(
                "name must contain only lowercase letters, digits, and underscores"
            )
        return v

    @model_validator(mode="after")
    def validate_rule_combination(self) -> FlagCreate:
        if self.rule_type == "percentage":
            if self.rule_value is None:
                raise ValueError("rule_value is required for percentage rule type")
            try:
                pct = float(self.rule_value)
            except ValueError:
                raise ValueError("rule_value must be a numeric string for percentage type")
            if not (0 <= pct <= 100):
                raise ValueError("percentage must be between 0 and 100")
        if self.rule_type == "group" and not self.rule_value:
            raise ValueError("rule_value (comma-separated group names) required for group type")
        return self


class FlagUpdateRule(BaseModel):
    rule_type: Literal["everyone", "group", "percentage"]
    rule_value: Optional[str] = None


class FlagResponse(BaseModel):
    id: int
    name: str
    enabled: bool
    rule_type: str
    rule_value: Optional[str]
    created_at: str
    updated_at: str

    model_config = {"from_attributes": True}


# ── Remote Configs ───────────────────────────────────────────────────────────

class ConfigCreate(BaseModel):
    key: str = Field(
        ...,
        min_length=1,
        max_length=100,
        examples=["welcome_message"],
    )
    value: str = Field(..., max_length=5000)
    value_type: Literal["string", "number", "boolean"] = "string"

    @field_validator("key")
    @classmethod
    def key_must_be_slug(cls, v: str) -> str:
        if not re.match(r"^[a-z0-9_]+$", v):
            raise ValueError(
                "key must contain only lowercase letters, digits, and underscores"
            )
        return v


class ConfigUpdate(BaseModel):
    value: str = Field(..., max_length=5000)
    value_type: Literal["string", "number", "boolean"] = "string"


class ConfigResponse(BaseModel):
    id: int
    key: str
    value: str
    value_type: str
    created_at: str
    updated_at: str

    model_config = {"from_attributes": True}


# ── Generic ──────────────────────────────────────────────────────────────────

class HealthResponse(BaseModel):
    status: str
    app: str
    version: str
    flags_count: int
    configs_count: int


class MessageResponse(BaseModel):
    message: str