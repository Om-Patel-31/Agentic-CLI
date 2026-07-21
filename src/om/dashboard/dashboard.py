from __future__ import annotations

from datetime import datetime
from time import sleep

from rich.console import Console, Group, RenderableType
from rich.live import Live
from rich.panel import Panel
from rich.table import Table
from rich.text import Text

from om.core.config import AppConfig
from om.core.store import SQLiteStore


ROLE_NAMES = ("planner", "researcher", "coder", "reviewer")


def dashboard_view(config: AppConfig) -> RenderableType:
    """Build the dashboard from the latest durable runtime state."""
    store = SQLiteStore(config.state_db)
    store.initialize()
    tasks = store.list_task_rows()[:8]
    messages = store.list_recent_messages()

    active_by_role: dict[str, str] = {role: "idle" for role in ROLE_NAMES}
    for message in reversed(messages):
        # Assignments describe the recipient's next state; results and events
        # describe the sender that produced them.
        role = message["receiver"] if message["kind"] == "assign" else message["sender"]
        if role in active_by_role:
            active_by_role[role] = "working" if message["status"] == "running" else message["status"]
    if tasks and tasks[0]["status"] == "completed":
        for role in active_by_role:
            active_by_role[role] = "idle"

    agents = Table(title="Agents", expand=True)
    agents.add_column("Role", style="bold cyan")
    agents.add_column("State")
    agents.add_column("Model")
    for role in ROLE_NAMES:
        state = active_by_role[role]
        style = {"working": "yellow", "completed": "green", "failed": "red"}.get(state, "dim")
        agents.add_row(role.title(), Text(state, style=style), f"{config.model_label_for_role(role)} [{config.model_id_for_role(role)}]")

    task_table = Table(title="Recent Tasks", expand=True)
    task_table.add_column("ID", justify="right", width=5)
    task_table.add_column("Task")
    task_table.add_column("Status")
    task_table.add_column("Owner")
    if tasks:
        for task in tasks:
            status = task["status"]
            task_table.add_row(str(task["id"]), task["title"], Text(status, style={"completed": "green", "running": "yellow", "failed": "red"}.get(status, "white")), task["owner"] or "-")
    else:
        task_table.add_row("-", "No tasks yet", "queued", "-")

    activity = Table(title="Bus Activity", expand=True)
    activity.add_column("When", width=9)
    activity.add_column("Route")
    activity.add_column("Kind")
    activity.add_column("Task", justify="right", width=5)
    if messages:
        for message in messages[:8]:
            created = datetime.fromisoformat(message["created_at"]).astimezone().strftime("%H:%M:%S")
            route = f"{message['sender']} -> {message['receiver'] or 'broadcast'}"
            activity.add_row(created, route, message["kind"], message["task_id"] or "-")
    else:
        activity.add_row("-", "Waiting for agent messages", "-", "-")

    header = Panel(
        f"Workspace: {config.workspace_root}\nOllama: {config.ollama_base_url}\nRefreshes from SQLite task and bus-message state.",
        title="om dashboard",
        border_style="blue",
    )
    return Group(header, agents, task_table, activity)


def render_dashboard(config: AppConfig, watch: bool = False, refresh_per_second: float = 2.0) -> None:
    """Render once, or keep a Rich Live view open until Ctrl+C."""
    console = Console()
    if not watch:
        console.print(dashboard_view(config))
        return

    refresh_per_second = max(refresh_per_second, 0.2)
    try:
        with Live(dashboard_view(config), console=console, refresh_per_second=refresh_per_second, screen=True) as live:
            while True:
                live.update(dashboard_view(config), refresh=True)
                sleep(1 / refresh_per_second)
    except KeyboardInterrupt:
        console.print("Dashboard closed.")
