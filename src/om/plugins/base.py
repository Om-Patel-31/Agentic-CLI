from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import Mapping
from typing import Any


class ToolPlugin(ABC):
    name: str = "tool"
    description: str = ""

    @abstractmethod
    def run(self, arguments: Mapping[str, Any]) -> Any:
        raise NotImplementedError
