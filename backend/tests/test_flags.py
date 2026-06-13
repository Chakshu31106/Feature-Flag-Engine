# ── LIST ──────────────────────────────────────────────────────────────────────

def test_list_flags_empty_db(client):
    r = client.get("/flags/")
    assert r.status_code == 200
    assert r.json() == []


def test_list_flags_returns_all(seeded_client):
    r = seeded_client.get("/flags/")
    assert r.status_code == 200
    assert len(r.json()) == 2


# ── CREATE ────────────────────────────────────────────────────────────────────

def test_create_flag_everyone_rule(client):
    payload = {"name": "new_checkout", "enabled": False, "rule_type": "everyone"}
    r = client.post("/flags/", json=payload)
    assert r.status_code == 201
    data = r.json()
    assert data["name"] == "new_checkout"
    assert data["enabled"] is False
    assert data["rule_type"] == "everyone"
    assert data["rule_value"] is None
    assert data["id"] is not None


def test_create_flag_defaults_to_disabled(client):
    r = client.post("/flags/", json={"name": "defaulted"})
    assert r.status_code == 201
    assert r.json()["enabled"] is False


def test_create_flag_group_rule(client):
    payload = {
        "name": "beta_ui",
        "enabled": True,
        "rule_type": "group",
        "rule_value": "beta,internal",
    }
    r = client.post("/flags/", json=payload)
    assert r.status_code == 201
    assert r.json()["rule_value"] == "beta,internal"


def test_create_flag_percentage_rule(client):
    payload = {
        "name": "rollout_10",
        "enabled": True,
        "rule_type": "percentage",
        "rule_value": "10",
    }
    r = client.post("/flags/", json=payload)
    assert r.status_code == 201
    assert r.json()["rule_type"] == "percentage"
    assert r.json()["rule_value"] == "10"


def test_create_flag_duplicate_name_returns_409(client):
    payload = {"name": "dup_flag", "enabled": False, "rule_type": "everyone"}
    r1 = client.post("/flags/", json=payload)
    assert r1.status_code == 201
    r2 = client.post("/flags/", json=payload)
    assert r2.status_code == 409


def test_create_flag_invalid_name_uppercase_returns_422(client):
    r = client.post("/flags/", json={"name": "InvalidName", "enabled": False})
    assert r.status_code == 422


def test_create_flag_invalid_name_spaces_returns_422(client):
    r = client.post("/flags/", json={"name": "has spaces", "enabled": False})
    assert r.status_code == 422


def test_create_flag_percentage_without_value_returns_422(client):
    r = client.post("/flags/", json={"name": "bad_pct", "rule_type": "percentage"})
    assert r.status_code == 422


def test_create_flag_percentage_over_100_returns_422(client):
    r = client.post("/flags/", json={
        "name": "bad_pct2",
        "rule_type": "percentage",
        "rule_value": "150",
    })
    assert r.status_code == 422


def test_create_flag_percentage_negative_returns_422(client):
    r = client.post("/flags/", json={
        "name": "neg_pct",
        "rule_type": "percentage",
        "rule_value": "-5",
    })
    assert r.status_code == 422


def test_create_flag_group_without_value_returns_422(client):
    r = client.post("/flags/", json={"name": "bad_group", "rule_type": "group"})
    assert r.status_code == 422


# ── GET SINGLE ────────────────────────────────────────────────────────────────

def test_get_flag_by_id(client):
    created = client.post("/flags/", json={"name": "get_me", "enabled": True}).json()
    r = client.get(f"/flags/{created['id']}")
    assert r.status_code == 200
    assert r.json()["name"] == "get_me"
    assert r.json()["enabled"] is True


def test_get_flag_not_found_returns_404(client):
    r = client.get("/flags/99999")
    assert r.status_code == 404


# ── TOGGLE ────────────────────────────────────────────────────────────────────

def test_toggle_on_to_off(client):
    flag = client.post("/flags/", json={"name": "toggler", "enabled": True}).json()
    r = client.patch(f"/flags/{flag['id']}/toggle")
    assert r.status_code == 200
    assert r.json()["enabled"] is False


def test_toggle_off_to_on(client):
    flag = client.post("/flags/", json={"name": "toggler2", "enabled": False}).json()
    r = client.patch(f"/flags/{flag['id']}/toggle")
    assert r.status_code == 200
    assert r.json()["enabled"] is True


def test_toggle_twice_restores_original_state(client):
    flag = client.post("/flags/", json={"name": "toggler3", "enabled": True}).json()
    client.patch(f"/flags/{flag['id']}/toggle")
    r = client.patch(f"/flags/{flag['id']}/toggle")
    assert r.json()["enabled"] is True


def test_toggle_nonexistent_returns_404(client):
    r = client.patch("/flags/99999/toggle")
    assert r.status_code == 404


# ── UPDATE RULE ───────────────────────────────────────────────────────────────

def test_update_rule_everyone_to_group(client):
    flag = client.post("/flags/", json={"name": "rule_flag", "enabled": True}).json()
    r = client.put(
        f"/flags/{flag['id']}/rule",
        json={"rule_type": "group", "rule_value": "beta"},
    )
    assert r.status_code == 200
    data = r.json()
    assert data["rule_type"] == "group"
    assert data["rule_value"] == "beta"


def test_update_rule_to_percentage(client):
    flag = client.post("/flags/", json={"name": "pct_flag", "enabled": True}).json()
    r = client.put(
        f"/flags/{flag['id']}/rule",
        json={"rule_type": "percentage", "rule_value": "25"},
    )
    assert r.status_code == 200
    assert r.json()["rule_type"] == "percentage"
    assert r.json()["rule_value"] == "25"


def test_update_rule_back_to_everyone(client):
    flag = client.post("/flags/", json={
        "name": "back_flag",
        "rule_type": "group",
        "rule_value": "beta",
    }).json()
    r = client.put(
        f"/flags/{flag['id']}/rule",
        json={"rule_type": "everyone"},
    )
    assert r.status_code == 200
    assert r.json()["rule_type"] == "everyone"


def test_update_rule_nonexistent_returns_404(client):
    r = client.put("/flags/99999/rule", json={"rule_type": "everyone"})
    assert r.status_code == 404


# ── DELETE ────────────────────────────────────────────────────────────────────

def test_delete_flag_removes_it(client):
    flag = client.post("/flags/", json={"name": "delete_me", "enabled": False}).json()
    r = client.delete(f"/flags/{flag['id']}")
    assert r.status_code == 200
    assert "deleted" in r.json()["message"]
    assert client.get(f"/flags/{flag['id']}").status_code == 404


def test_delete_nonexistent_returns_404(client):
    r = client.delete("/flags/99999")
    assert r.status_code == 404


def test_deleted_flag_not_in_list(client):
    flag = client.post("/flags/", json={"name": "gone_soon", "enabled": False}).json()
    client.delete(f"/flags/{flag['id']}")
    names = [f["name"] for f in client.get("/flags/").json()]
    assert "gone_soon" not in names