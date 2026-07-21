from __future__ import annotations

from collections.abc import Mapping
from pathlib import Path
from typing import Any

from om.plugins.base import ToolPlugin


class FilesystemTool(ToolPlugin):
    name = "filesystem"
    description = "Read and write files in the workspace."

    def __init__(self, workspace_root: Path) -> None:
        self.workspace_root = workspace_root

    def run(self, arguments: Mapping[str, Any]) -> str:
        action = str(arguments.get("action", "read"))
        raw_path = str(arguments.get("path", ""))
        target = (self.workspace_root / raw_path).resolve()

        if self.workspace_root not in target.parents and target != self.workspace_root:
            raise ValueError("Path must stay inside the workspace root.")

        if action == "read":
            return target.read_text(encoding="utf-8")
        if action == "write":
            content = str(arguments.get("content", ""))
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(content, encoding="utf-8")
            return str(target)
        raise ValueError(f"Unsupported filesystem action: {action}")
