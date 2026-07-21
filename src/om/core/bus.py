from __future__ import annotations

import asyncio
from collections.abc import Mapping

from om.core.schema import BusMessage


class EventBus:
    def __init__(self) -> None:
        self._queue: asyncio.Queue[BusMessage] = asyncio.Queue()

    async def publish(self, message: BusMessage | Mapping[str, object]) -> None:
        validated = message if isinstance(message, BusMessage) else BusMessage.model_validate(message)
        await self._queue.put(validated)

    async def receive(self) -> BusMessage:
        return await self._queue.get()

    def empty(self) -> bool:
        return self._queue.empty()
