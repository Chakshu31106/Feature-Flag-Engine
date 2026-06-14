"""
Real-time endpoints:
  GET /ws/flags  — WebSocket (primary transport)
  GET /events    — SSE fallback (Flutter Web / browser EventSource)
  GET /ws/stats  — Active connection count
"""
import asyncio
import json
from typing import AsyncGenerator

from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from fastapi.responses import StreamingResponse

from app.broker import broker
from app.database import get_connection

router = APIRouter(tags=["realtime"])


# ── Helpers ───────────────────────────────────────────────────────────────────

def _fetch_snapshot() -> str:
    """
    Synchronous DB fetch of all flags, returned as a JSON string.
    Called via asyncio.to_thread so it doesn't block the event loop.
    """
    with get_connection() as conn:
        rows = conn.execute(
            "SELECT id, name, enabled, rule_type, rule_value "
            "FROM feature_flags ORDER BY id"
        ).fetchall()

    flags = []
    for r in rows:
        flags.append({
            "id": r["id"],
            "name": r["name"],
            "enabled": bool(r["enabled"]),
            "rule_type": r["rule_type"],
            "rule_value": r["rule_value"],
        })

    return json.dumps({"type": "snapshot", "flags": flags})


async def _get_snapshot() -> str:
    """Run the sync DB fetch in a thread so the event loop stays free."""
    return await asyncio.to_thread(_fetch_snapshot)


# ── WebSocket ─────────────────────────────────────────────────────────────────

@router.websocket("/ws/flags")
async def websocket_flags(websocket: WebSocket):
    """
    WebSocket endpoint.

    Flow:
      1. Client connects.
      2. Server immediately sends a full flag snapshot so the client
         never starts in a stale state.
      3. Every subsequent flag toggle or rule change is pushed as a
         delta event — client never needs to poll.
      4. A 30-second heartbeat ping keeps the connection alive through
         proxies and NAT devices.
      5. On disconnect (intentional or network drop), the subscriber
         is removed from the broker automatically.
    """
    await websocket.accept()
    sub_id, queue = broker.subscribe()

    try:
        # Step 2 — full snapshot on connect
        snapshot = await _get_snapshot()
        await websocket.send_text(snapshot)

        # Step 3+4 — forward broker events; send heartbeat on idle
        while True:
            try:
                message = await asyncio.wait_for(queue.get(), timeout=30.0)
                await websocket.send_text(message)
            except asyncio.TimeoutError:
                await websocket.send_text(json.dumps({"type": "ping"}))

    except WebSocketDisconnect:
        pass
    except Exception:
        pass
    finally:
        broker.unsubscribe(sub_id)


# ── SSE fallback ──────────────────────────────────────────────────────────────

async def _sse_generator(
    queue: asyncio.Queue, sub_id: int
) -> AsyncGenerator[str, None]:
    """
    Yields SSE-formatted strings.

    SSE format:
        event: <event-name>\\n
        data: <json-string>\\n
        \\n
    """
    try:
        # Initial snapshot so the client is up to date on connect
        snapshot = await _get_snapshot()
        yield f"event: snapshot\ndata: {snapshot}\n\n"

        while True:
            try:
                message = await asyncio.wait_for(queue.get(), timeout=30.0)
                yield f"event: flag_update\ndata: {message}\n\n"
            except asyncio.TimeoutError:
                # SSE comment line used as a keep-alive heartbeat
                yield ": heartbeat\n\n"

    except asyncio.CancelledError:
        pass
    finally:
        broker.unsubscribe(sub_id)


@router.get("/events", summary="SSE fallback for real-time updates")
async def sse_events():
    """
    Server-Sent Events endpoint.

    Use this when WebSockets are unavailable (Flutter Web, browser
    EventSource API, corporate proxies that block WS upgrades).

    The client connects once; the server pushes events as they happen.
    Reconnection is handled automatically by the EventSource API.
    """
    sub_id, queue = broker.subscribe()
    return StreamingResponse(
        _sse_generator(queue, sub_id),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",   # Disable Nginx buffering
            "Connection": "keep-alive",
        },
    )


# ── Stats ─────────────────────────────────────────────────────────────────────

@router.get("/ws/stats", summary="Active connection count")
async def ws_stats():
    """
    Returns the current number of active WebSocket + SSE subscribers.
    Useful for monitoring and the load test.
    """
    return {"active_connections": broker.subscriber_count}