# om

Local multi-agent CLI for planning, coding, research, and review.

`om` is a local multi-agent CLI for planning, coding, research, and review.
It is designed to run offline on your machine through local Ollama models, with a simple SQLite-backed task store and a live Rich dashboard.

## What it does

- Runs a planner -> researcher -> coder -> reviewer workflow
- Stores tasks, events, messages, and artifacts in SQLite
- Lets you choose models by number for each role
- Works offline when Ollama is available locally
- Captures research sources with website title, URL, and excerpt when web search is used
- Provides a terminal dashboard for status and model assignments

## Recommended role assignments

These are the current recommended offline defaults for best fit by task:

- Planner: `3` - Gemma 2 2B
- Coder: `2` - Qwen2.5 Coder 7B
- Researcher: `1` - Llama 3.2 3B
- Reviewer: `4` - Phi 3 Mini

Apply them at any time with:

```powershell
python -m om models recommend
```

You can also override a role manually:

```powershell
python -m om models set planner 3
python -m om models set coder 2
python -m om models set researcher 1
python -m om models set reviewer 4
```

## Model presets

`om models list` shows the currently assigned offline presets:

| Number | Role | Model | Label |
| --- | --- | --- | --- |
| `1` | researcher | `llama3.2:3b` | Llama 3.2 3B |
| `2` | coder | `qwen2.5-coder:7b` | Qwen2.5 Coder 7B |
| `3` | planner | `gemma2:2b` | Gemma 2 2B |
| `4` | reviewer | `phi3:mini` | Phi 3 Mini |

## Requirements

- Python 3.10+
- Ollama installed locally if you want model-backed generation
- GitPython and the other Python dependencies listed in `requirements.txt`

## Install

### Option 1: editable install

```powershell
py -3.10 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -e .
```

### Option 2: requirements file

```powershell
py -3.10 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

## First run

Initialize the local workspace state:

```powershell
python -m om init
```

That creates the `.om/` directory and SQLite database for the current workspace.

## Common commands

### Show status

```powershell
python -m om status
```

Shows the workspace path, SQLite path, Ollama endpoint, and the assigned model for each role.

### Show presets

```powershell
python -m om models list
```

Lists the numbered model presets available for each role.

### Save recommended defaults

```powershell
python -m om models recommend
```

Persists the recommended offline role assignments into `.om/settings.json`.

### Run a task

```powershell
python -m om build "Bootstrap parser" --description "Create the first task pipeline."
```

You can also override a single task run without changing saved defaults:

```powershell
python -m om build "Role model test" --planner-model 3 --coder-model 2 --researcher-model 1 --reviewer-model 4
```

### Open the dashboard

```powershell
python -m om dashboard
```

Shows the current role assignments and model numbers in a terminal dashboard.

## Offline behavior

`om` is built to keep the workflow local. If Ollama is reachable on `http://localhost:11434`, the CLI uses your local models. If the model backend is unavailable, the runtime falls back to deterministic local text so the pipeline still completes.

The default model assignments are stored locally in `.om/settings.json`, so your choices stay on your machine.

## Research sources

The researcher stage can capture source citations when web search is available. When it finds sources, it records:

- Source type
- Website title
- URL
- Short excerpt

If no external source is available, it will say that no websites were used.

## Project files

- `.om/state.sqlite3` stores tasks, events, messages, artifacts, and notes
- `.om/settings.json` stores your selected model numbers per role
- `requirements.txt` lists the runtime dependencies

## Notes

- The CLI entrypoint is `om`
- The package is installed from `src/om`
- The current workflow is planner -> researcher -> coder -> reviewer

- A packaged Python project for Python 3.12+
- A Typer-based `om` CLI entrypoint
- SQLite-backed core primitives for tasks, messages, and events
- Lightweight agent, tool, model, and dashboard stubs

## Next steps

1. Create a virtual environment and install the project in editable mode.
2. Run `om init` to create the local workspace folders and SQLite database.
3. Wire the planner, coder, reviewer, and researcher agents into the bus.
4. Replace the placeholder dashboard with a live Rich or Textual view.

## Local setup

If `om` is not recognized, install the project into the active Python environment first:

```powershell
py -3.10 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -e .
om init
```

If you prefer a requirements file, use `python -m pip install -r requirements.txt` after activating the environment.

## Commands

- `om init` prepares the local project state.
- `om status` shows the configured paths and runtime defaults.
- `om dashboard` opens the starter dashboard view.
