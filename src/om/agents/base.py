from __future__ import annotations

from abc import ABC, abstractmethod

from om.core.schema import TaskRecord


class BaseAgent(ABC):
    name: str = "agent"

    async def receive_task(self, task: TaskRecord) -> TaskRecord:
        return task

    @abstractmethod
    async def run(self, task: TaskRecord) -> TaskRecord:
        raise NotImplementedError
