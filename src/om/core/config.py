from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path


DEFAULT_ROLE_MODELS: dict[str, int] = {
    "planner": 3,
    "coder": 2,
    "researcher": 1,
    "reviewer": 4,
}

DEFAULT_MODEL_PRESETS: dict[int, dict[str, str]] = {
    1: {"name": "llama3.2:3b", "label": "Llama 3.2 3B", "role": "planner"},
    2: {"name": "qwen2.5-coder:7b", "label": "Qwen2.5 Coder 7B", "role": "coder"},
    3: {"name": "gemma2:2b", "label": "Gemma 2 2B", "role": "researcher"},
    4: {"name": "phi3:mini", "label": "Phi 3 Mini", "role": "reviewer"},
}


@dataclass(slots=True)
class AppConfig:
    workspace_root: Path
    state_dir: Path
    state_db: Path
    settings_path: Path
    role_model_ids: dict[str, int] = field(default_factory=lambda: dict(DEFAULT_ROLE_MODELS))
    ollama_base_url: str = "http://localhost:11434"

    def ensure_paths(self) -> None:
        self.workspace_root.mkdir(parents=True, exist_ok=True)
        self.state_dir.mkdir(parents=True, exist_ok=True)
        self.state_db.parent.mkdir(parents=True, exist_ok=True)
        if not self.settings_path.exists():
            self.save_settings()

    def save_settings(self) -> None:
        self.settings_path.parent.mkdir(parents=True, exist_ok=True)
        payload = {"role_model_ids": self.role_model_ids}
        self.settings_path.write_text(json.dumps(payload, indent=2, sort_keys=True), encoding="utf-8")

    def save_role_model_ids(self, role_model_ids: dict[str, int]) -> None:
        self.role_model_ids = dict(role_model_ids)
        self.save_settings()

    def model_id_for_role(self, role: str) -> int:
        return self.role_model_ids.get(role, DEFAULT_ROLE_MODELS[role])

    def model_name_for_role(self, role: str) -> str:
        model_id = self.model_id_for_role(role)
        return DEFAULT_MODEL_PRESETS[model_id]["name"]

    def model_label_for_role(self, role: str) -> str:
        model_id = self.model_id_for_role(role)
        return DEFAULT_MODEL_PRESETS[model_id]["label"]


def load_config(workspace_root: Path | None = None) -> AppConfig:
    root = (workspace_root or Path.cwd()).resolve()
    state_dir = root / ".om"
    settings_path = state_dir / "settings.json"
    role_model_ids = dict(DEFAULT_ROLE_MODELS)

    if settings_path.exists():
        payload = json.loads(settings_path.read_text(encoding="utf-8"))
        loaded = payload.get("role_model_ids", {})
        for role, model_id in loaded.items():
            if str(role) in role_model_ids:
                role_model_ids[str(role)] = int(model_id)

    return AppConfig(
        workspace_root=root,
        state_dir=state_dir,
        state_db=state_dir / "state.sqlite3",
        settings_path=settings_path,
        role_model_ids=role_model_ids,
    )
