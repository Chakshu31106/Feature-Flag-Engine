## Day 3 — Real-Time Engine
**Status:** ✅ Complete

### What was built
- In-process pub-sub broker (asyncio.Queue per subscriber)
- WebSocket endpoint /ws/flags — full snapshot on connect, delta events on change
- SSE fallback endpoint /events — for Flutter Web / EventSource clients
- Heartbeat ping every 30s to keep connections alive through proxies
- Broadcast fires on PATCH /toggle and PUT /rule updates
- /ws/stats endpoint for monitoring active connections
- 60+ tests passing including broker unit tests and WS broadcast tests
- Load test: 20 concurrent clients, all receive broadcast < 50ms

### Design decisions
- asyncio.Queue per subscriber (not a shared list of callbacks) — backpressure is automatic
- asyncio.to_thread for DB calls inside async endpoints — event loop stays free
- SSE uses 30s comment heartbeat — keeps connection through Nginx / AWS ALB (60s idle timeout)