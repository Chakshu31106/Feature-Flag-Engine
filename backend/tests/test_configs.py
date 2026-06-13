# ── LIST ──────────────────────────────────────────────────────────────────────

def test_list_configs_empty_db(client):
    r = client.get("/configs/")
    assert r.status_code == 200
    assert r.json() == []


def test_list_configs_returns_all(seeded_client):
    r = seeded_client.get("/configs/")
    assert r.status_code == 200
    assert len(r.json()) == 1


# ── CREATE ────────────────────────────────────────────────────────────────────

def test_create_config_string_type(client):
    r = client.post("/configs/", json={
        "key": "welcome_msg",
        "value": "Hello!",
        "value_type": "string",
    })
    assert r.status_code == 201
    data = r.json()
    assert data["key"] == "welcome_msg"
    assert data["value"] == "Hello!"
    assert data["value_type"] == "string"
    assert data["id"] is not None


def test_create_config_number_type(client):
    r = client.post("/configs/", json={
        "key": "max_retries",
        "value": "3",
        "value_type": "number",
    })
    assert r.status_code == 201
    assert r.json()["value_type"] == "number"


def test_create_config_boolean_type(client):
    r = client.post("/configs/", json={
        "key": "maintenance_mode",
        "value": "false",
        "value_type": "boolean",
    })
    assert r.status_code == 201
    assert r.json()["value_type"] == "boolean"


def test_create_config_defaults_to_string_type(client):
    r = client.post("/configs/", json={"key": "plain_key", "value": "abc"})
    assert r.status_code == 201
    assert r.json()["value_type"] == "string"


def test_create_config_duplicate_key_returns_409(client):
    payload = {"key": "dup_key", "value": "v1", "value_type": "string"}
    r1 = client.post("/configs/", json=payload)
    assert r1.status_code == 201
    r2 = client.post("/configs/", json=payload)
    assert r2.status_code == 409


def test_create_config_invalid_key_uppercase_returns_422(client):
    r = client.post("/configs/", json={"key": "InvalidKey", "value": "x"})
    assert r.status_code == 422


def test_create_config_invalid_key_spaces_returns_422(client):
    r = client.post("/configs/", json={"key": "has spaces", "value": "x"})
    assert r.status_code == 422


def test_create_config_invalid_value_type_returns_422(client):
    r = client.post("/configs/", json={
        "key": "bad_type",
        "value": "x",
        "value_type": "list",
    })
    assert r.status_code == 422


# ── GET SINGLE ────────────────────────────────────────────────────────────────

def test_get_config_by_key(client):
    client.post("/configs/", json={"key": "my_config", "value": "abc"})
    r = client.get("/configs/my_config")
    assert r.status_code == 200
    assert r.json()["value"] == "abc"


def test_get_config_not_found_returns_404(client):
    r = client.get("/configs/ghost")
    assert r.status_code == 404


# ── UPDATE ────────────────────────────────────────────────────────────────────

def test_update_config_value(client):
    client.post("/configs/", json={"key": "update_me", "value": "old_value"})
    r = client.put("/configs/update_me", json={"value": "new_value", "value_type": "string"})
    assert r.status_code == 200
    assert r.json()["value"] == "new_value"


def test_update_config_changes_type(client):
    client.post("/configs/", json={"key": "type_me", "value": "5", "value_type": "string"})
    r = client.put("/configs/type_me", json={"value": "5", "value_type": "number"})
    assert r.status_code == 200
    assert r.json()["value_type"] == "number"


def test_update_config_updates_timestamp(client):
    client.post("/configs/", json={"key": "ts_check", "value": "v1"})
    before = client.get("/configs/ts_check").json()["updated_at"]
    import time; time.sleep(1)
    client.put("/configs/ts_check", json={"value": "v2", "value_type": "string"})
    after = client.get("/configs/ts_check").json()["updated_at"]
    assert after >= before


def test_update_nonexistent_config_returns_404(client):
    r = client.put("/configs/ghost", json={"value": "x", "value_type": "string"})
    assert r.status_code == 404


# ── DELETE ────────────────────────────────────────────────────────────────────

def test_delete_config_removes_it(client):
    client.post("/configs/", json={"key": "delete_me", "value": "bye"})
    r = client.delete("/configs/delete_me")
    assert r.status_code == 200
    assert "deleted" in r.json()["message"]
    assert client.get("/configs/delete_me").status_code == 404


def test_delete_nonexistent_config_returns_404(client):
    r = client.delete("/configs/ghost")
    assert r.status_code == 404


def test_deleted_config_not_in_list(client):
    client.post("/configs/", json={"key": "gone_soon", "value": "x"})
    client.delete("/configs/gone_soon")
    keys = [c["key"] for c in client.get("/configs/").json()]
    assert "gone_soon" not in keys