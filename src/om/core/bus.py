from __future__ import annotations

import asyncio
from collections.abc import Awaitable, Callable, Mapping

from om.core.schema import BusMessage


class EventBus:
    """Route typed messages between named workers.

    A worker gets its own queue, which prevents one agent from accidentally
    consuming work intended for another agent.
    """

    def __init__(self) -> None:
        self._queue: asyncio.Queue[BusMessage] = asyncio.Queue()
        self._inboxes: dict[str, asyncio.Queue[BusMessage]] = {}
        self._listeners: list[Callable[[BusMessage], Awaitable[None] | None]] = []

    def register(self, name: str) -> None:
        if not name:
            raise ValueError("Worker name is required.")
        self._inboxes.setdefault(name, asyncio.Queue())

    def add_listener(self, listener: Callable[[BusMessage], Awaitable[None] | None]) -> None:
        self._listeners.append(listener)

    async def publish(self, message: BusMessage | Mapping[str, object]) -> None:
        validated = message if isinstance(message, BusMessage) else BusMessage.model_validate(message)
        await self._queue.put(validated)
        if validated.receiver:
            inbox = self._inboxes.get(validated.receiver)
            if inbox is None:
                raise ValueError(f"No worker registered as '{validated.receiver}'.")
            await inbox.put(validated)
        else:
            for inbox in self._inboxes.values():
                await inbox.put(validated)

        for listener in self._listeners:
            outcome = listener(validated)
            if asyncio.iscoroutine(outcome):
                await outcome

    async def receive(self, recipient: str | None = None) -> BusMessage:
        if recipient is None:
            return await self._queue.get()
        if recipient not in self._inboxes:
            raise ValueError(f"No worker registered as '{recipient}'.")
        return await self._inboxes[recipient].get()

    def empty(self) -> bool:
        return self._queue.empty()
