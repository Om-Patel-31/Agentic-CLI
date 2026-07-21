from __future__ import annotations

from rich.console import Console
from rich.panel import Panel
from rich.table import Table

from om.core.config import AppConfig


def render_dashboard(config: AppConfig) -> None:
    console = Console()
    table = Table(title="Agent Overview", expand=True)
    table.add_column("Agent")
    table.add_column("State")
    table.add_row("Planner", f"{config.model_label_for_role('planner')} [{config.model_id_for_role('planner')}]")
    table.add_row("Coder", f"{config.model_label_for_role('coder')} [{config.model_id_for_role('coder')}]")
    table.add_row("Research", f"{config.model_label_for_role('researcher')} [{config.model_id_for_role('researcher')}]")
    table.add_row("Reviewer", f"{config.model_label_for_role('reviewer')} [{config.model_id_for_role('reviewer')}]")

    presets = Table(title="Assigned Offline Models", expand=True)
    presets.add_column("Role")
    presets.add_column("Number")
    presets.add_column("Model")
    presets.add_row("Planner", str(config.model_id_for_role("planner")), config.model_name_for_role("planner"))
    presets.add_row("Coder", str(config.model_id_for_role("coder")), config.model_name_for_role("coder"))
    presets.add_row("Research", str(config.model_id_for_role("researcher")), config.model_name_for_role("researcher"))
    presets.add_row("Reviewer", str(config.model_id_for_role("reviewer")), config.model_name_for_role("reviewer"))

    console.print(
        Panel.fit(
            f"Workspace: {config.workspace_root}\n"
            f"Ollama: {config.ollama_base_url}\n"
            f"Offline mode: enabled",
            title="om dashboard",
        )
    )
    console.print(table)
    console.print(presets)
