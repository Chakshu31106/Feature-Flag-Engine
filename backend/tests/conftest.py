import app.database as db_module
import pytest
from fastapi.testclient import TestClient


@pytest.fixture(scope="function")
def client(tmp_path, monkeypatch):
    """
    Isolated TestClient for each test function.

    Strategy:
      - Patch app.database.DATABASE_PATH to a temp file befor the
        TestClient starts, so the lifespan create_tables() call writes
        to the test DB, not the real one.
      - tmp_path is unique per test → no state leaks between tests.
    """
    db_path = str(tmp_path / "test.db")
    monkeypatch.setattr(db_module, "DATABASE_PATH", db_path)

    from app.main import app

    with TestClient(app) as c:
        yield c


@pytest.fixture
def seeded_client(client):
    """
    Client pre-loaded with 2 flags and 1 config.
    Used by tests that need data to already exist.
    """
    client.post("/flags/", json={
        "name": "dark_mode",
        "enabled": True,
        "rule_type": "everyone",
    })
    client.post("/flags/", json={
        "name": "beta_feature",
        "enabled": False,
        "rule_type": "group",
        "rule_value": "beta",
    })
    client.post("/configs/", json={
        "key": "welcome_message",
        "value": "Hello!",
        "value_type": "string",
    })
    return client