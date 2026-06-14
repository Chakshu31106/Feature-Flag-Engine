"""
Lightweight in-process pub-sub broker.

Each subscriber gets its own asyncio.Queue. When a flag is toggled
or its rule is updated, the router calls broker.publish() and every
connected WebSocket/SSE client receives the delta event instantly.

No external dependencies — pure Python asyncio.
"""

import asyncio
import json
from typing import Dict, Tuple


class ConnectionBroker:
    def __init__(self) -> None:
        # Maps a unique subscriber id → its asyncio.Queue
        self._subscribers: Dict[int, asyncio.Queue] = {}
        self._next_id: int = 0

    def subscribe(self) -> Tuple[int, asyncio.Queue]:
        """
        Registering a new subscriber.
        Returns (sub_id, queue) — sub_id is needed to unsubscribe later.
        Queue is bounded at 100 messages; a full queue means the client
        is too slow and will be dropped on the next publish.
        """
        sub_id = self._next_id
        self._next_id += 1
        self._subscribers[sub_id] = asyncio.Queue(maxsize=100)
        return sub_id, self._subscribers[sub_id]

    def unsubscribe(self, sub_id: int) -> None:
        """Remove a subscriber. Safe to call even if id is gone."""
        self._subscribers.pop(sub_id, None)

    async def publish(self, event: dict) -> None:
        """
        Broadcasting a JSON-serialisable event to every subscriber.
        Drops clients whose queues are full (they are too slow).
        """
        message = json.dumps(event)
        dead: list[int] = []

        for sub_id, queue in list(self._subscribers.items()):
            try:
                queue.put_nowait(message)
            except asyncio.QueueFull:
                dead.append(sub_id)

        for sub_id in dead:
            self.unsubscribe(sub_id)

    @property
    def subscriber_count(self) -> int:
        return len(self._subscribers)


# Module-level singleton — imported by routers
broker = ConnectionBroker()

