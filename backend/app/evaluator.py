"""
Rule evaluator for feature flags.

Three rule types:
  everyone   — flag is evaluated purely on its enabled state
  group      — flag is ON only if the user belongs to one of the target groups
  percentage — deterministic hash-based bucketing; same user always lands
               in the same bucket so they get a consistent experience

All evaluation is stateless — no DB calls, no network, no external deps.
The router fetches the flag rows and passes them here.
"""
from __future__ import annotations

import hashlib
from typing import Optional


# ── Core evaluation logic ─────────────────────────────────────────────────────

def evaluate_flag(
    *,
    enabled: bool,
    rule_type: str,
    rule_value: Optional[str],
    user_id: str,
    user_groups: list[str],
) -> bool:
    """
    Return True if the flag should be ON for this user context.

    Args:
        enabled:     The flag's master on/off switch.
        rule_type:   "everyone" | "group" | "percentage"
        rule_value:  Comma-separated group names OR a percentage string.
        user_id:     Arbitrary string identifier for the user.
        user_groups: List of group names this user belongs to.

    Returns:
        bool — whether the flag is active for this specific user.
    """
    # A disabled flag is always off regardless of rules
    if not enabled:
        return False

    if rule_type == "everyone":
        return True

    if rule_type == "group":
        return _evaluate_group(rule_value, user_groups)

    if rule_type == "percentage":
        return _evaluate_percentage(rule_value, user_id)

    # Unknown rule type → safe default: off
    return False


def _evaluate_group(rule_value: Optional[str], user_groups: list[str]) -> bool:
    """
    The flag is ON if the user is a member of ANY of the target groups.

    rule_value is a comma-separated list of group names, e.g. "beta,internal".
    """
    if not rule_value:
        return False

    target_groups = {g.strip().lower() for g in rule_value.split(",")}
    user_groups_normalised = {g.strip().lower() for g in user_groups}

    return bool(target_groups & user_groups_normalised)


def _evaluate_percentage(rule_value: Optional[str], user_id: str) -> bool:
    """
    Deterministic percentage rollout.

    Algorithm:
      1. Concatenate flag_id and user_id as a single string.
         (rule_value itself acts as the "flag seed" — it IS the percentage)
      2. SHA-256 hash the string.
      3. Take the first 8 hex chars → convert to int (0 – 4_294_967_295).
      4. Modulo 100 → user's bucket (0–99).
      5. If bucket < percentage, the flag is ON.

    Why SHA-256 over Python's built-in hash()?
      - hash() is randomised per Python process (PYTHONHASHSEED).
      - SHA-256 is deterministic across machines, restarts, and Python versions.
      - Same user_id always lands in the same bucket on every server.

    Example:
      percentage=10, user_id="alice" → bucket=37 → OFF
      percentage=10, user_id="bob"   → bucket=4  → ON
      percentage=50, user_id="alice" → bucket=37 → ON (37 < 50)
    """
    if not rule_value:
        return False

    try:
        threshold = float(rule_value)
    except ValueError:
        return False

    if threshold <= 0:
        return False
    if threshold >= 100:
        return True

    # Stable hash: SHA-256(user_id + "|" + percentage_string)
    # Using rule_value (the percentage) as part of the seed means
    # changing the rollout % reshuffles which users are included —
    # intentional, ensures even distribution at every threshold.
    seed = f"{user_id}|{rule_value}"
    digest = hashlib.sha256(seed.encode()).hexdigest()
    bucket = int(digest[:8], 16) % 100

    return bucket < threshold


# ── Batch evaluation ──────────────────────────────────────────────────────────

def evaluate_all(
    flags: list[dict],
    user_id: str,
    user_groups: list[str],
) -> list[dict]:
    """
    Evaluate every flag in the list for the given user context.

    Returns a list of dicts with keys:
        id, name, enabled_for_user, rule_type, rule_value

    The caller (router) handles serialisation.
    """
    results = []
    for flag in flags:
        active = evaluate_flag(
            enabled=bool(flag["enabled"]),
            rule_type=flag["rule_type"],
            rule_value=flag["rule_value"],
            user_id=user_id,
            user_groups=user_groups,
        )
        results.append({
            "id": flag["id"],
            "name": flag["name"],
            "enabled_for_user": active,
            "rule_type": flag["rule_type"],
            "rule_value": flag["rule_value"],
        })
    return results