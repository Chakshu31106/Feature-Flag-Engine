"""
Pure Python dataclasses that mirror the SQLite rows.
No ORM — we map raw sqlite3.Row objects here.
"""
from __future__ import annotations
from dataclasses import dataclass
from typing import Optional


@dataclass
class FeatureFlag:
    id: int
    name: str
    enabled: bool
    rule_type: str          # 'everyone' | 'group' | 'percentage'
    rule_value: Optional[str]
    created_at: str
    updated_at: str

    @staticmethod
    def from_row(row: object) -> FeatureFlag:
        return FeatureFlag(
            id=row["id"],
            name=row["name"],
            enabled=bool(row["enabled"]),
            rule_type=row["rule_type"],
            rule_value=row["rule_value"],
            created_at=row["created_at"],
            updated_at=row["updated_at"],
        )


@dataclass
class RemoteConfig:
    id: int
    key: str
    value: str
    value_type: str         # 'string' | 'number' | 'boolean'
    created_at: str
    updated_at: str

    @staticmethod
    def from_row(row: object) -> RemoteConfig:
        return RemoteConfig(
            id=row["id"],
            key=row["key"],
            value=row["value"],
            value_type=row["value_type"],
            created_at=row["created_at"],
            updated_at=row["updated_at"],
        )