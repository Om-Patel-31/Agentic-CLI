from __future__ import annotations

from collections.abc import Mapping
from pathlib import Path
from typing import Any

from om.plugins.base import ToolPlugin

try:
    from git import Repo
except Exception:  # pragma: no cover - optional dependency guard
    Repo = None


class GitTool(ToolPlugin):
    name = "git"
    description = "Inspect git state for the workspace."

    def __init__(self, repository_root: Path) -> None:
        self.repository_root = repository_root

    def run(self, arguments: Mapping[str, Any]) -> str:
        if Repo is None:
            raise RuntimeError("GitPython is not installed.")

        repo = Repo(self.repository_root)
        action = str(arguments.get("action", "status"))

        if action == "status":
            return repo.git.status()
        if action == "branch":
            return repo.active_branch.name
        raise ValueError(f"Unsupported git action: {action}")
