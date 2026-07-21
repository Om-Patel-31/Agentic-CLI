from __future__ import annotations

import sys
from pathlib import Path

import typer
from rich.console import Console
from rich.panel import Panel
from rich.table import Table

from om.core.config import DEFAULT_MODEL_PRESETS, load_config
from om.core.runtime import run_build
from om.core.store import SQLiteStore
from om.dashboard.dashboard import render_dashboard

app = typer.Typer(help="Local multi-agent CLI for AI workers.")
console = Console()

models_app = typer.Typer(help="Inspect and select local offline models.")
app.add_typer(models_app, name="models")

RECOMMENDED_ROLE_MODELS = {
    "planner": 3,
    "coder": 2,
    "researcher": 1,
    "reviewer": 4,
}


@app.command()
def init(workspace: Path = typer.Option(Path.cwd(), help="Workspace root to initialize.")) -> None:
    """Initialize local folders and the SQLite state database."""
    config = load_config(workspace)
    config.ensure_paths()

    store = SQLiteStore(config.state_db)
    store.initialize()

    console.print(
        Panel.fit(
            f"Initialized om in [bold]{config.workspace_root}[/bold]\n"
            f"State DB: [bold]{config.state_db}[/bold]",
            title="om init",
        )
    )


@app.command()
def status(workspace: Path = typer.Option(Path.cwd(), help="Workspace root to inspect.")) -> None:
    """Show the current project defaults."""
    config = load_config(workspace)
    console.print(
        Panel.fit(
            "\n".join(
                [
                    f"Workspace: {config.workspace_root}",
                    f"State DB: {config.state_db}",
                    f"Ollama URL: {config.ollama_base_url}",
                    f"Planner model: {config.model_label_for_role('planner')} ({config.model_name_for_role('planner')})",
                    f"Coder model: {config.model_label_for_role('coder')} ({config.model_name_for_role('coder')})",
                    f"Research model: {config.model_label_for_role('researcher')} ({config.model_name_for_role('researcher')})",
                    f"Reviewer model: {config.model_label_for_role('reviewer')} ({config.model_name_for_role('reviewer')})",
                ]
            ),
            title="om status",
        )
    )


@app.command()
def dashboard(
    workspace: Path = typer.Option(Path.cwd(), help="Workspace root to inspect."),
    watch: bool = typer.Option(True, "--watch/--once", help="Keep the Rich dashboard live until Ctrl+C."),
    refresh_per_second: float = typer.Option(2.0, min=0.2, max=10.0, help="Dashboard refresh rate."),
) -> None:
    """Show the live task and agent activity dashboard."""
    config = load_config(workspace)
    config.ensure_paths()
    SQLiteStore(config.state_db).initialize()
    render_dashboard(config, watch=watch, refresh_per_second=refresh_per_second)


@models_app.command("list")
def list_models() -> None:
    """List the assigned offline model numbers."""
    table = Table(title="Offline Model Presets", expand=True)
    table.add_column("Number")
    table.add_column("Role")
    table.add_column("Model")
    table.add_column("Label")
    for model_id, preset in sorted(DEFAULT_MODEL_PRESETS.items()):
        table.add_row(str(model_id), preset["role"], preset["name"], preset["label"])
    console.print(table)


@models_app.command("set")
def set_model(
    role: str = typer.Argument(..., help="Role name: planner, coder, researcher, or reviewer."),
    number: int = typer.Argument(..., help="Assigned model number to use for that role."),
    workspace: Path = typer.Option(Path.cwd(), help="Workspace root to update."),
) -> None:
    """Assign a numbered offline model preset to a role."""
    config = load_config(workspace)
    config.ensure_paths()
    if role not in {"planner", "coder", "researcher", "reviewer"}:
        raise typer.BadParameter("Role must be planner, coder, researcher, or reviewer.")
    if number not in DEFAULT_MODEL_PRESETS:
        raise typer.BadParameter(f"Unknown model number {number}. Run `om models list` first.")
    config.role_model_ids[role] = number
    config.save_role_model_ids(config.role_model_ids)
    preset = DEFAULT_MODEL_PRESETS[number]
    console.print(
        Panel.fit(
            f"Assigned {role} -> {number} ({preset['label']}, {preset['name']})",
            title="om models set",
        )
    )


@models_app.command("recommend")
def recommend_models(workspace: Path = typer.Option(Path.cwd(), help="Workspace root to update.")) -> None:
    """Persist the recommended offline model assignment for every role."""
    config = load_config(workspace)
    config.ensure_paths()
    config.save_role_model_ids(RECOMMENDED_ROLE_MODELS)

    table = Table(title="Recommended Role Models", expand=True)
    table.add_column("Role")
    table.add_column("Number")
    table.add_column("Model")
    table.add_column("Label")
    for role, model_id in RECOMMENDED_ROLE_MODELS.items():
        preset = DEFAULT_MODEL_PRESETS[model_id]
        table.add_row(role, str(model_id), preset["name"], preset["label"])
    console.print(table)
    console.print(Panel.fit("Recommended offline model defaults saved.", title="om models recommend"))


@app.command()
def build(
    title: str = typer.Argument(..., help="Task title to build."),
    description: str = typer.Option("", help="Optional task description."),
    planner_model: int = typer.Option(0, help="Override planner model number for this task. Use 0 to keep the saved assignment."),
    coder_model: int = typer.Option(0, help="Override coder model number for this task. Use 0 to keep the saved assignment."),
    researcher_model: int = typer.Option(0, help="Override researcher model number for this task. Use 0 to keep the saved assignment."),
    reviewer_model: int = typer.Option(0, help="Override reviewer model number for this task. Use 0 to keep the saved assignment."),
    workspace: Path = typer.Option(Path.cwd(), help="Workspace root to inspect."),
) -> None:
    """Run the planner -> coder -> reviewer workflow for a task."""
    config = load_config(workspace)
    config.ensure_paths()
    store = SQLiteStore(config.state_db)
    store.initialize()

    role_model_ids = dict(config.role_model_ids)
    overrides = {
        "planner": planner_model,
        "coder": coder_model,
        "researcher": researcher_model,
        "reviewer": reviewer_model,
    }
    for role, number in overrides.items():
        if number:
            if number not in DEFAULT_MODEL_PRESETS:
                raise typer.BadParameter(f"Unknown model number {number} for {role}. Run `om models list` first.")
            role_model_ids[role] = number

    result = run_build(
        store=store,
        model_names={role: DEFAULT_MODEL_PRESETS[number]["name"] for role, number in role_model_ids.items()},
        ollama_base_url=config.ollama_base_url,
        title=title,
        description=description,
        workspace_root=config.workspace_root,
    )

    table = Table(title="Build Summary", expand=True)
    table.add_column("Stage")
    table.add_column("Status")
    table.add_row("Planner", "Done")
    table.add_row("Research", "Done")
    table.add_row("Coder", "Done")
    table.add_row("Reviewer", "Done")

    console.print(Panel.fit(f"Task: {result.summary.task.title}\nStatus: completed", title="om task"))
    console.print(
        Panel.fit(
            "\n".join(
                [
                    f"Planner: {DEFAULT_MODEL_PRESETS[role_model_ids['planner']]['label']} ({DEFAULT_MODEL_PRESETS[role_model_ids['planner']]['name']})",
                    f"Coder: {DEFAULT_MODEL_PRESETS[role_model_ids['coder']]['label']} ({DEFAULT_MODEL_PRESETS[role_model_ids['coder']]['name']})",
                    f"Research: {DEFAULT_MODEL_PRESETS[role_model_ids['researcher']]['label']} ({DEFAULT_MODEL_PRESETS[role_model_ids['researcher']]['name']})",
                    f"Reviewer: {DEFAULT_MODEL_PRESETS[role_model_ids['reviewer']]['label']} ({DEFAULT_MODEL_PRESETS[role_model_ids['reviewer']]['name']})",
                ]
            ),
            title="Selected Models",
        )
    )
    console.print(table)
    for line in result.logs:
        console.print(f"- {line}")

    research_sources = result.summary.researcher.sources_used if result.summary.researcher else []
    if research_sources:
        console.print("Sources used by research:")
        for source in research_sources:
            console.print(f"- {source.source_type}: {source.title} {source.url or ''}".rstrip())
    else:
        console.print("Sources used by research: none (offline/local only)")


@app.command(name="run")
def run_task(
    title: str = typer.Argument(..., help="Short task title."),
    description: str = typer.Argument("", help="Optional task details."),
    workspace: Path = typer.Option(Path.cwd(), help="Workspace in which to run the task."),
) -> None:
    """Run a task with the saved defaults; initialization happens automatically."""
    build(
        title=title,
        description=description,
        planner_model=0,
        coder_model=0,
        researcher_model=0,
        reviewer_model=0,
        workspace=workspace,
    )


@app.callback()
def app_callback() -> None:
    """Entry point for the om CLI."""


def _expand_shorthand(arguments: list[str]) -> list[str]:
    """Translate ``om <model> do <task>`` into the regular build command."""
    if len(arguments) < 4 or arguments[2].lower() != "do":
        return arguments

    try:
        model_id = int(arguments[1])
    except ValueError:
        return arguments

    task_parts = arguments[3:]
    forwarded_options: list[str] = []
    for index, value in enumerate(task_parts):
        if value == "--workspace" or value.startswith("--workspace="):
            forwarded_options = task_parts[index:]
            task_parts = task_parts[:index]
            break

    task = " ".join(task_parts).strip()
    if not task:
        return arguments

    overrides = [option for role in ("planner", "researcher", "coder", "reviewer") for option in (f"--{role}-model", str(model_id))]
    return [arguments[0], "build", task, *overrides, *forwarded_options]


def main() -> None:
    """Run the CLI, including the concise model/task shorthand."""
    sys.argv[:] = _expand_shorthand(sys.argv)
    app()
