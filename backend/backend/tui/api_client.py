"""
Synchronous HTTP client for the Feature Flag API.
"""
from __future__ import annotations

import httpx

BASE_URL = "http://localhost:8000"
TIMEOUT  = 5.0


def _get(path: str) -> dict | list:
    with httpx.Client(base_url=BASE_URL, timeout=TIMEOUT) as client:
        r = client.get(path)
        r.raise_for_status()
        return r.json()


def _patch(path: str) -> dict:
    with httpx.Client(base_url=BASE_URL, timeout=TIMEOUT) as client:
        r = client.patch(path)
        r.raise_for_status()
        return r.json()


def _put(path: str, payload: dict) -> dict:
    with httpx.Client(base_url=BASE_URL, timeout=TIMEOUT) as client:
        r = client.put(path, json=payload)
        r.raise_for_status()
        return r.json()


# ── Public API ────────────────────────────────────────────────────────────────

def fetch_flags() -> list[dict]:
    """Return all flags ordered by creation time."""
    return _get("/flags/")


def fetch_configs() -> list[dict]:
    """Return all remote config variables."""
    return _get("/configs/")


def toggle_flag(flag_id: int) -> dict:
    """Toggle a flag ON/OFF. Returns the updated flag."""
    return _patch(f"/flags/{flag_id}/toggle")


def update_rule(flag_id: int, rule_type: str, rule_value: str | None) -> dict:
    """Update the targeting rule for a flag."""
    return _put(
        f"/flags/{flag_id}/rule",
        {"rule_type": rule_type, "rule_value": rule_value},
    )


def update_config(key: str, value: str, value_type: str) -> dict:
    """Update a config variable's value."""
    return _put(
        f"/configs/{key}",
        {"value": value, "value_type": value_type},
    )


def health_check() -> bool:
    """Return True if the server is reachable."""
    try:
        _get("/health")
        return True
    except Exception:
        return False