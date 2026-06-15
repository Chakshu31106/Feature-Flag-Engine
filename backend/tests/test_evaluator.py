"""
Tests for the pure-Python rule evaluator.
No DB, no HTTP — pure unit tests.
"""
import pytest
from app.evaluator import evaluate_flag, evaluate_all, _evaluate_percentage


# ── everyone rule ─────────────────────────────────────────────────────────────

def test_everyone_enabled_returns_true():
    assert evaluate_flag(
        enabled=True, rule_type="everyone",
        rule_value=None, user_id="alice", user_groups=[],
    ) is True


def test_everyone_disabled_returns_false():
    assert evaluate_flag(
        enabled=False, rule_type="everyone",
        rule_value=None, user_id="alice", user_groups=[],
    ) is False


def test_everyone_rule_ignores_groups():
    assert evaluate_flag(
        enabled=True, rule_type="everyone",
        rule_value=None, user_id="alice", user_groups=["beta"],
    ) is True


# ── disabled master switch ────────────────────────────────────────────────────

def test_disabled_flag_always_off_regardless_of_rule():
    # Even if user is in the target group
    assert evaluate_flag(
        enabled=False, rule_type="group",
        rule_value="beta", user_id="alice", user_groups=["beta"],
    ) is False


def test_disabled_flag_always_off_for_percentage():
    assert evaluate_flag(
        enabled=False, rule_type="percentage",
        rule_value="100", user_id="alice", user_groups=[],
    ) is False


# ── group rule ────────────────────────────────────────────────────────────────

def test_group_user_in_single_target_group():
    assert evaluate_flag(
        enabled=True, rule_type="group",
        rule_value="beta", user_id="alice", user_groups=["beta"],
    ) is True


def test_group_user_not_in_target_group():
    assert evaluate_flag(
        enabled=True, rule_type="group",
        rule_value="beta", user_id="bob", user_groups=["standard"],
    ) is False


def test_group_user_in_one_of_multiple_target_groups():
    assert evaluate_flag(
        enabled=True, rule_type="group",
        rule_value="beta,internal,qa", user_id="charlie", user_groups=["internal"],
    ) is True


def test_group_user_in_no_groups():
    assert evaluate_flag(
        enabled=True, rule_type="group",
        rule_value="beta", user_id="dave", user_groups=[],
    ) is False


def test_group_rule_is_case_insensitive():
    assert evaluate_flag(
        enabled=True, rule_type="group",
        rule_value="Beta", user_id="eve", user_groups=["beta"],
    ) is True


def test_group_rule_value_none_returns_false():
    assert evaluate_flag(
        enabled=True, rule_type="group",
        rule_value=None, user_id="frank", user_groups=["beta"],
    ) is False


def test_group_rule_with_spaces_in_rule_value():
    assert evaluate_flag(
        enabled=True, rule_type="group",
        rule_value="beta, internal", user_id="alice", user_groups=["internal"],
    ) is True


# ── percentage rule ───────────────────────────────────────────────────────────

def test_percentage_100_always_on():
    assert evaluate_flag(
        enabled=True, rule_type="percentage",
        rule_value="100", user_id="anyone", user_groups=[],
    ) is True


def test_percentage_0_always_off():
    assert evaluate_flag(
        enabled=True, rule_type="percentage",
        rule_value="0", user_id="anyone", user_groups=[],
    ) is False


def test_percentage_is_deterministic_same_user_same_result():
    kwargs = dict(
        enabled=True, rule_type="percentage",
        rule_value="50", user_groups=[],
    )
    result_1 = evaluate_flag(user_id="stable_user", **kwargs)
    result_2 = evaluate_flag(user_id="stable_user", **kwargs)
    assert result_1 == result_2


def test_percentage_same_user_consistent_across_1000_calls():
    """
    The same user must always land in the same bucket.
    This is the core guarantee of deterministic rollout.
    """
    results = set()
    for _ in range(1000):
        r = evaluate_flag(
            enabled=True, rule_type="percentage",
            rule_value="50", user_id="consistent_alice", user_groups=[],
        )
        results.add(r)
    # All 1000 calls must return the same value
    assert len(results) == 1


def test_percentage_distribution_roughly_matches_threshold():
    """
    With 1000 distinct users and a 10% rollout,
    roughly 10% (±5%) should be active.
    """
    active = sum(
        1 for i in range(1000)
        if evaluate_flag(
            enabled=True, rule_type="percentage",
            rule_value="10", user_id=f"user_{i}", user_groups=[],
        )
    )
    # Should be between 50 and 150 (10% ± 5%)
    assert 50 <= active <= 150, f"Expected ~100, got {active}"


def test_percentage_distribution_50_percent():
    """50% rollout should include roughly half of users."""
    active = sum(
        1 for i in range(1000)
        if evaluate_flag(
            enabled=True, rule_type="percentage",
            rule_value="50", user_id=f"user_{i}", user_groups=[],
        )
    )
    assert 400 <= active <= 600, f"Expected ~500, got {active}"


def test_percentage_rule_value_none_returns_false():
    assert evaluate_flag(
        enabled=True, rule_type="percentage",
        rule_value=None, user_id="alice", user_groups=[],
    ) is False


def test_percentage_invalid_value_returns_false():
    assert evaluate_flag(
        enabled=True, rule_type="percentage",
        rule_value="not_a_number", user_id="alice", user_groups=[],
    ) is False


def test_percentage_different_users_may_get_different_results():
    """Two users should not always get the same outcome at 50%."""
    results = {
        evaluate_flag(
            enabled=True, rule_type="percentage",
            rule_value="50", user_id=f"user_{i}", user_groups=[],
        )
        for i in range(100)
    }
    # With 100 users at 50% we expect both True and False to appear
    assert True in results
    assert False in results


# ── unknown rule type ─────────────────────────────────────────────────────────

def test_unknown_rule_type_returns_false():
    assert evaluate_flag(
        enabled=True, rule_type="unknown_future_rule",
        rule_value=None, user_id="alice", user_groups=[],
    ) is False


# ── evaluate_all (batch) ──────────────────────────────────────────────────────

def test_evaluate_all_empty_list():
    assert evaluate_all([], user_id="alice", user_groups=[]) == []


def test_evaluate_all_returns_one_result_per_flag():
    flags = [
        {"id": 1, "name": "f1", "enabled": True,  "rule_type": "everyone", "rule_value": None},
        {"id": 2, "name": "f2", "enabled": False, "rule_type": "everyone", "rule_value": None},
        {"id": 3, "name": "f3", "enabled": True,  "rule_type": "group",    "rule_value": "beta"},
    ]
    results = evaluate_all(flags, user_id="alice", user_groups=["beta"])
    assert len(results) == 3


def test_evaluate_all_correct_active_states():
    flags = [
        {"id": 1, "name": "on_flag",    "enabled": True,  "rule_type": "everyone", "rule_value": None},
        {"id": 2, "name": "off_flag",   "enabled": False, "rule_type": "everyone", "rule_value": None},
        {"id": 3, "name": "beta_flag",  "enabled": True,  "rule_type": "group",    "rule_value": "beta"},
        {"id": 4, "name": "other_flag", "enabled": True,  "rule_type": "group",    "rule_value": "premium"},
    ]
    results = evaluate_all(flags, user_id="alice", user_groups=["beta"])
    by_name = {r["name"]: r["enabled_for_user"] for r in results}

    assert by_name["on_flag"]    is True
    assert by_name["off_flag"]   is False
    assert by_name["beta_flag"]  is True
    assert by_name["other_flag"] is False


def test_evaluate_all_result_contains_required_keys():
    flags = [{"id": 1, "name": "f", "enabled": True, "rule_type": "everyone", "rule_value": None}]
    result = evaluate_all(flags, user_id="x", user_groups=[])[0]
    assert "id" in result
    assert "name" in result
    assert "enabled_for_user" in result
    assert "rule_type" in result
    assert "rule_value" in result