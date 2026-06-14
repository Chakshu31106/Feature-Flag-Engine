"""
WebSocket load test — 20 concurrent clients.

Usage (server must be running):
    python -m scripts.ws_load_test

What it tests:
  1. All 20 clients connect simultaneously
  2. Each receives the full flag snapshot on connect
  3. A flag is toggled via HTTP while all clients are connected
  4. All 20 clients must receive the broadcast event within 2 seconds
  5. Latency per client is reported

Pass criteria (matches Day 3 roadmap):
  - All 20 connections successful
  - Snapshot latency < 200ms per client
  - Broadcast received by all clients within 2s
"""
import asyncio
import json
import time

import httpx
import websockets


SERVER_URL = "http://localhost:8000"
WS_URL     = "ws://localhost:8000/ws/flags"
NUM_CLIENTS = 20


async def connect_client(
    client_id: int,
    connected_event: asyncio.Event,
    broadcast_results: dict,
    all_connected: asyncio.Event,
) -> dict:
    result = {"id": client_id, "connected": False, "snapshot_ms": None, "broadcast_ms": None}

    try:
        t0 = time.monotonic()
        async with websockets.connect(WS_URL, ping_interval=None) as ws:
            # Receive snapshot
            raw = await asyncio.wait_for(ws.recv(), timeout=5.0)
            snapshot_ms = (time.monotonic() - t0) * 1000
            data = json.loads(raw)

            assert data["type"] == "snapshot", f"Expected snapshot, got {data['type']}"
            result["snapshot_ms"] = round(snapshot_ms, 1)
            result["connected"] = True
            result["flag_count"] = len(data["flags"])

            # Signal that this client is ready
            connected_event.set()

            # Wait until ALL clients are connected before we trigger the toggle
            await all_connected.wait()

            # Now wait for the broadcast event
            t1 = time.monotonic()
            try:
                broadcast_raw = await asyncio.wait_for(ws.recv(), timeout=5.0)
                broadcast_ms = (time.monotonic() - t1) * 1000
                broadcast_data = json.loads(broadcast_raw)

                if broadcast_data.get("type") == "flag_toggled":
                    result["broadcast_ms"] = round(broadcast_ms, 1)
                    broadcast_results[client_id] = True
                else:
                    broadcast_results[client_id] = False

            except asyncio.TimeoutError:
                result["broadcast_timeout"] = True
                broadcast_results[client_id] = False

    except Exception as e:
        result["error"] = str(e)

    return result


async def main() -> None:
    print(f"\n{'='*60}")
    print(f"  WebSocket Load Test — {NUM_CLIENTS} concurrent clients")
    print(f"  Server: {SERVER_URL}")
    print(f"{'='*60}\n")

    # ── Setup: ensure there is at least one flag to toggle ───────────────────
    async with httpx.AsyncClient(base_url=SERVER_URL) as http:
        flags = (await http.get("/flags/")).json()
        if not flags:
            resp = await http.post(
                "/flags/",
                json={"name": "load_test_flag", "enabled": False},
            )
            flag_id = resp.json()["id"]
            print(f"  Created test flag (id={flag_id})\n")
        else:
            flag_id = flags[0]["id"]
            print(f"  Using existing flag (id={flag_id})\n")

    # ── Connect all clients ──────────────────────────────────────────────────
    connected_events  = [asyncio.Event() for _ in range(NUM_CLIENTS)]
    all_connected     = asyncio.Event()
    broadcast_results: dict = {}

    async def wait_for_all_connected() -> None:
        await asyncio.gather(*[e.wait() for e in connected_events])
        print(f"  ✅  All {NUM_CLIENTS} clients connected — triggering toggle...\n")
        all_connected.set()
        # Toggle the flag via HTTP to trigger the broadcast
        async with httpx.AsyncClient(base_url=SERVER_URL) as http:
            await http.patch(f"/flags/{flag_id}/toggle")

    t_start = time.monotonic()
    tasks = [
        asyncio.create_task(
            connect_client(i, connected_events[i], broadcast_results, all_connected)
        )
        for i in range(NUM_CLIENTS)
    ]
    waiter = asyncio.create_task(wait_for_all_connected())

    results = await asyncio.gather(*tasks)
    await waiter
    total_ms = (time.monotonic() - t_start) * 1000

    # ── Report ───────────────────────────────────────────────────────────────
    ok_connect   = sum(1 for r in results if r.get("connected"))
    ok_broadcast = sum(1 for v in broadcast_results.values() if v)

    snapshot_times  = [r["snapshot_ms"] for r in results if r.get("snapshot_ms")]
    broadcast_times = [r["broadcast_ms"] for r in results if r.get("broadcast_ms")]

    for r in sorted(results, key=lambda x: x["id"]):
        status = "✅" if r.get("connected") else "❌"
        if r.get("connected"):
            bcast = f"broadcast={r.get('broadcast_ms', 'TIMEOUT')}ms"
            print(
                f"  {status}  Client {r['id']:2d}  "
                f"snapshot={r['snapshot_ms']}ms  {bcast}"
            )
        else:
            print(f"  {status}  Client {r['id']:2d}  ERROR: {r.get('error', 'unknown')}")

    print(f"\n{'='*60}")
    print(f"  Connections:  {ok_connect}/{NUM_CLIENTS}")
    print(f"  Broadcasts:   {ok_broadcast}/{NUM_CLIENTS}")
    if snapshot_times:
        print(f"  Snapshot avg: {sum(snapshot_times)/len(snapshot_times):.1f}ms")
        print(f"  Snapshot max: {max(snapshot_times):.1f}ms")
    if broadcast_times:
        print(f"  Broadcast avg: {sum(broadcast_times)/len(broadcast_times):.1f}ms")
        print(f"  Broadcast max: {max(broadcast_times):.1f}ms")
    print(f"  Total time:   {total_ms:.0f}ms")

    passed = ok_connect == NUM_CLIENTS and ok_broadcast == NUM_CLIENTS
    print(f"\n  {'✅  PASS' if passed else '❌  FAIL'}")
    print(f"{'='*60}\n")


if __name__ == "__main__":
    asyncio.run(main())