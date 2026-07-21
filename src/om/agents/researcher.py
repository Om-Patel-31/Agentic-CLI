from __future__ import annotations

from om.agents.base import BaseAgent
from om.core.schema import TaskRecord


class ResearcherAgent(BaseAgent):
    name = "researcher"

    async def run(self, task: TaskRecord) -> TaskRecord:
        return task
