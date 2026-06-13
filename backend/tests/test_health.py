def test_health_returns_ok(client):
    r = client.get("/health")
    assert r.status_code == 200
    data = r.json()
    assert data["status"] == "ok"
    assert data["version"] == "0.1.0"
    assert "flags_count" in data
    assert "configs_count" in data


def test_health_counts_reflect_seeded_data(seeded_client):
    r = seeded_client.get("/health")
    data = r.json()
    assert data["flags_count"] == 2
    assert data["configs_count"] == 1