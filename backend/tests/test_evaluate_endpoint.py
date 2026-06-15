"""
Integration tests for GET /flags/evaluate.
These hit the real FastAPI endpoint via TestClient.
"""


# ── Setup helpers ─────────────────────────────────────────────────────────────

def _create_flag(client, name, enabled, rule_type="everyone", rule_value=None):
    payload = {"name": name, "enabled": enabled, "rule_type": rule_type}
    if rule_value is not None:
        payload["rule_value"] = rule_value
    return client.post("/flags/", json=payload).json()


# ── Basic endpoint behaviour ──────────────────────────────────────────────────

def test_evaluate_requires_user_id(client):
    r = client.get("/flags/evaluate")
    assert r.status_code == 422


def test_evaluate_empty_db_returns_empty_list(client):
    r = client.get("/flags/evaluate?user_id=alice")
    assert r.status_code == 200
    data = r.json()
    assert data["user_id"] == "alice"
    assert data["flags"] == []
    assert data["total"] == 0
    assert data["active"] == 0


def test_evaluate_returns_correct_user_id_and_groups(client):
    r = client.get("/flags/evaluate?user_id=alice&groups=beta,internal")
    data = r.json()
    assert data["user_id"] == "alice"
    assert "beta" in data["groups"]
    assert "internal" in data["groups"]


def test_evaluate_response_shape(client):
    _create_flag(client, "shape_flag", True)
    r = client.get("/flags/evaluate?user_id=alice")
    data = r.json()
    assert "user_id" in data
    assert "groups" in data
    assert "flags" in data
    assert "total" in data
    assert "active" in data
    flag = data["flags"][0]
    assert "id" in flag
    assert "name" in flag
    assert "enabled_for_user" in flag
    assert "rule_type" in flag


# ── everyone rule via endpoint ────────────────────────────────────────────────

def test_evaluate_everyone_enabled_flag_is_active(client):
    _create_flag(client, "ev_on", True, "everyone")
    r = client.get("/flags/evaluate?user_id=alice")
    flag = next(f for f in r.json()["flags"] if f["name"] == "ev_on")
    assert flag["enabled_for_user"] is True


def test_evaluate_everyone_disabled_flag_is_inactive(client):
    _create_flag(client, "ev_off", False, "everyone")
    r = client.get("/flags/evaluate?user_id=alice")
    flag = next(f for f in r.json()["flags"] if f["name"] == "ev_off")
    assert flag["enabled_for_user"] is False


# ── group rule via endpoint ───────────────────────────────────────────────────

def test_evaluate_group_user_in_group_sees_flag(client):
    _create_flag(client, "beta_flag", True, "group", "beta")
    r = client.get("/flags/evaluate?user_id=alice&groups=beta")
    flag = next(f for f in r.json()["flags"] if f["name"] == "beta_flag")
    assert flag["enabled_for_user"] is True


def test_evaluate_group_user_not_in_group_does_not_see_flag(client):
    _create_flag(client, "beta_only", True, "group", "beta")
    r = client.get("/flags/evaluate?user_id=bob&groups=standard")
    flag = next(f for f in r.json()["flags"] if f["name"] == "beta_only")
    assert flag["enabled_for_user"] is False


def test_evaluate_group_no_groups_param_does_not_see_group_flag(client):
    _create_flag(client, "group_flag", True, "group", "beta")
    r = client.get("/flags/evaluate?user_id=charlie")
    flag = next(f for f in r.json()["flags"] if f["name"] == "group_flag")
    assert flag["enabled_for_user"] is False


def test_evaluate_multiple_groups_user_in_one_matches(client):
    _create_flag(client, "multi_group", True, "group", "premium,internal")
    r = client.get("/flags/evaluate?user_id=dave&groups=internal")
    flag = next(f for f in r.json()["flags"] if f["name"] == "multi_group")
    assert flag["enabled_for_user"] is True


# ── percentage rule via endpoint ──────────────────────────────────────────────

def test_evaluate_percentage_100_always_active(client):
    _create_flag(client, "full_rollout", True, "percentage", "100")
    r = client.get("/flags/evaluate?user_id=anyone")
    flag = next(f for f in r.json()["flags"] if f["name"] == "full_rollout")
    assert flag["enabled_for_user"] is True


def test_evaluate_percentage_0_always_inactive(client):
    _create_flag(client, "no_rollout", True, "percentage", "0")
    r = client.get("/flags/evaluate?user_id=anyone")
    flag = next(f for f in r.json()["flags"] if f["name"] == "no_rollout")
    assert flag["enabled_for_user"] is False


def test_evaluate_percentage_deterministic_same_user(client):
    _create_flag(client, "det_flag", True, "percentage", "50")
    results = set()
    for _ in range(10):
        r = client.get("/flags/evaluate?user_id=stable_alice")
        flag = next(f for f in r.json()["flags"] if f["name"] == "det_flag")
        results.add(flag["enabled_for_user"])
    # All 10 calls for the same user must return the same result
    assert len(results) == 1


# ── active count ──────────────────────────────────────────────────────────────

def test_evaluate_active_count_is_correct(client):
    _create_flag(client, "a_on",  True,  "everyone")
    _create_flag(client, "b_on",  True,  "everyone")
    _create_flag(client, "c_off", False, "everyone")
    r = client.get("/flags/evaluate?user_id=alice")
    data = r.json()
    assert data["total"] == 3
    assert data["active"] == 2


# ── three user personas ───────────────────────────────────────────────────────

def test_three_user_personas(client):
    """
    Verifies the spec example:
      - new_checkout_flow: ON for beta group
      - dark_mode_beta:    OFF (disabled globally)
      - ai_recommendations: ON for everyone
    """
    _create_flag(client, "new_checkout_flow",  True,  "group",    "beta")
    _create_flag(client, "dark_mode_beta",     False, "everyone")
    _create_flag(client, "ai_recommendations", True,  "everyone")

    # Beta user
    r_beta = client.get("/flags/evaluate?user_id=beta_user&groups=beta").json()
    by_name_beta = {f["name"]: f["enabled_for_user"] for f in r_beta["flags"]}
    assert by_name_beta["new_checkout_flow"]  is True
    assert by_name_beta["dark_mode_beta"]     is False
    assert by_name_beta["ai_recommendations"] is True

    # Standard user
    r_std = client.get("/flags/evaluate?user_id=std_user").json()
    by_name_std = {f["name"]: f["enabled_for_user"] for f in r_std["flags"]}
    assert by_name_std["new_checkout_flow"]  is False
    assert by_name_std["dark_mode_beta"]     is False
    assert by_name_std["ai_recommendations"] is True

    # Internal user with multiple groups
    r_int = client.get(
        "/flags/evaluate?user_id=internal_user&groups=internal,beta"
    ).json()
    by_name_int = {f["name"]: f["enabled_for_user"] for f in r_int["flags"]}
    assert by_name_int["new_checkout_flow"]  is True
    assert by_name_int["ai_recommendations"] is True