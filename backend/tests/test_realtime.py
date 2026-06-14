import asyncio
import json

import pytest

from app.broker import ConnectionBroker


# ── Broker unit tests (isolated instances, no singleton) ──────────────────────

@pytest.mark.asyncio
async def test_broker_starts_empty():
    b = ConnectionBroker()
    assert b.subscriber_count == 0


@pytest.mark.asyncio
async def test_broker_subscribe_increments_count():
    b = ConnectionBroker()
    b.subscribe()
    assert b.subscriber_count == 1
    b.subscribe()
    assert b.subscriber_count == 2


@pytest.mark.asyncio
async def test_broker_unsubscribe_decrements_count():
    b = ConnectionBroker()
    sub_id, _ = b.subscribe()
    b.unsubscribe(sub_id)
    assert b.subscriber_count == 0


@pytest.mark.asyncio
async def test_broker_unsubscribe_nonexistent_is_safe():
    b = ConnectionBroker()
    b.unsubscribe(9999)   # must not raise


@pytest.mark.asyncio
async def test_broker_publish_delivers_to_subscriber():
    b = ConnectionBroker()
    sub_id, queue = b.subscribe()

    event = {"type": "flag_toggled", "id": 1, "enabled": True}
    await b.publish(event)

    msg = queue.get_nowait()
    assert json.loads(msg) == event
    b.unsubscribe(sub_id)


@pytest.mark.asyncio
async def test_broker_publish_delivers_to_all_subscribers():
    b = ConnectionBroker()
    ids_and_queues = [b.subscribe() for _ in range(5)]

    await b.publish({"type": "test", "value": 42})

    for sub_id, queue in ids_and_queues:
        assert not queue.empty(), f"Subscriber {sub_id} did not receive the event"
        b.unsubscribe(sub_id)


@pytest.mark.asyncio
async def test_broker_unsubscribed_client_gets_no_events():
    b = ConnectionBroker()
    sub_id, queue = b.subscribe()
    b.unsubscribe(sub_id)

    await b.publish({"type": "test"})

    assert queue.empty()


@pytest.mark.asyncio
async def test_broker_publish_multiple_events_in_order():
    b = ConnectionBroker()
    sub_id, queue = b.subscribe()

    for i in range(5):
        await b.publish({"seq": i})

    for i in range(5):
        msg = json.loads(queue.get_nowait())
        assert msg["seq"] == i

    b.unsubscribe(sub_id)


@pytest.mark.asyncio
async def test_broker_second_subscriber_does_not_get_earlier_events():
    b = ConnectionBroker()
    sub_id1, q1 = b.subscribe()

    await b.publish({"type": "before"})

    sub_id2, q2 = b.subscribe()   # subscribes AFTER the event

    assert not q1.empty()
    assert q2.empty()   # should not receive event published before subscribing

    b.unsubscribe(sub_id1)
    b.unsubscribe(sub_id2)


# ── WebSocket endpoint tests ──────────────────────────────────────────────────

def test_ws_connects_and_receives_snapshot(client):
    with client.websocket_connect("/ws/flags") as ws:
        data = ws.receive_json()
        assert data["type"] == "snapshot"
        assert "flags" in data
        assert isinstance(data["flags"], list)


def test_ws_snapshot_is_empty_on_fresh_db(client):
    with client.websocket_connect("/ws/flags") as ws:
        data = ws.receive_json()
        assert data["type"] == "snapshot"
        assert data["flags"] == []


def test_ws_snapshot_reflects_existing_flags(client):
    client.post("/flags/", json={"name": "flag_alpha", "enabled": True})
    client.post("/flags/", json={"name": "flag_beta", "enabled": False})

    with client.websocket_connect("/ws/flags") as ws:
        data = ws.receive_json()
        assert data["type"] == "snapshot"
        assert len(data["flags"]) == 2
        names = {f["name"] for f in data["flags"]}
        assert "flag_alpha" in names
        assert "flag_beta" in names


def test_ws_snapshot_enabled_field_is_bool_not_int(client):
    client.post("/flags/", json={"name": "bool_flag", "enabled": True})

    with client.websocket_connect("/ws/flags") as ws:
        data = ws.receive_json()
        flag = next(f for f in data["flags"] if f["name"] == "bool_flag")
        assert isinstance(flag["enabled"], bool)
        assert flag["enabled"] is True


def test_ws_receives_toggle_broadcast(client):
    flag = client.post(
        "/flags/", json={"name": "broadcast_flag", "enabled": False}
    ).json()

    with client.websocket_connect("/ws/flags") as ws:
        ws.receive_json()   # consume snapshot

        client.patch(f"/flags/{flag['id']}/toggle")

        event = ws.receive_json()
        assert event["type"] == "flag_toggled"
        assert event["id"] == flag["id"]
        assert event["name"] == "broadcast_flag"
        assert event["enabled"] is True


def test_ws_receives_rule_update_broadcast(client):
    flag = client.post(
        "/flags/", json={"name": "rule_flag", "enabled": True}
    ).json()

    with client.websocket_connect("/ws/flags") as ws:
        ws.receive_json()   # consume snapshot

        client.put(
            f"/flags/{flag['id']}/rule",
            json={"rule_type": "group", "rule_value": "beta"},
        )

        event = ws.receive_json()
        assert event["type"] == "rule_updated"
        assert event["id"] == flag["id"]
        assert event["rule_type"] == "group"
        assert event["rule_value"] == "beta"


def test_ws_toggle_twice_sends_two_events(client):
    flag = client.post(
        "/flags/", json={"name": "double_toggle", "enabled": False}
    ).json()

    with client.websocket_connect("/ws/flags") as ws:
        ws.receive_json()   # snapshot

        client.patch(f"/flags/{flag['id']}/toggle")
        e1 = ws.receive_json()
        assert e1["enabled"] is True

        client.patch(f"/flags/{flag['id']}/toggle")
        e2 = ws.receive_json()
        assert e2["enabled"] is False


# ── Stats endpoint ────────────────────────────────────────────────────────────

def test_ws_stats_returns_active_connections(client):
    r = client.get("/ws/stats")
    assert r.status_code == 200
    assert "active_connections" in r.json()
    assert isinstance(r.json()["active_connections"], int)


def test_ws_stats_count_increases_during_connection(client):
    before = client.get("/ws/stats").json()["active_connections"]

    with client.websocket_connect("/ws/flags") as ws:
        ws.receive_json()   # snapshot — connection is fully established
        during = client.get("/ws/stats").json()["active_connections"]
        assert during == before + 1

    after = client.get("/ws/stats").json()["active_connections"]
    assert after == before


# ── SSE endpoint ──────────────────────────────────────────────────────────────
# SSE is an infinite stream — TestClient cannot cleanly terminate it.
# Verified manually: curl -N http://localhost:8000/events
# See PROGRESS.md for manual verification output.

@pytest.mark.skip(reason="SSE infinite stream — tested manually via curl")
def test_sse_endpoint_returns_correct_content_type(client):
    pass


@pytest.mark.skip(reason="SSE infinite stream — tested manually via curl")
def test_sse_endpoint_sends_initial_snapshot(client):
    pass