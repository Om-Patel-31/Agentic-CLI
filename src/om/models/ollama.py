from __future__ import annotations

from collections.abc import Mapping

import httpx

from om.core.config import DEFAULT_MODEL_PRESETS


class OllamaClient:
    def __init__(self, base_url: str = "http://localhost:11434") -> None:
        self.base_url = base_url.rstrip("/")

    @staticmethod
    def preset_for_id(model_id: int) -> dict[str, str]:
        if model_id not in DEFAULT_MODEL_PRESETS:
            raise KeyError(f"Unknown model id: {model_id}")
        return DEFAULT_MODEL_PRESETS[model_id]

    @staticmethod
    def preset_list() -> list[dict[str, str]]:
        return [{"id": str(model_id), **preset} for model_id, preset in sorted(DEFAULT_MODEL_PRESETS.items())]

    async def health(self) -> bool:
        async with httpx.AsyncClient(base_url=self.base_url, timeout=5.0) as client:
            response = await client.get("/api/tags")
            return response.is_success

    async def generate(
        self,
        prompt: str,
        model: str,
        stream: bool = False,
        options: Mapping[str, object] | None = None,
    ) -> str:
        payload: dict[str, object] = {
            "model": model,
            "prompt": prompt,
            "stream": stream,
        }
        if options:
            payload["options"] = dict(options)

        async with httpx.AsyncClient(base_url=self.base_url, timeout=60.0) as client:
            response = await client.post("/api/generate", json=payload)
            response.raise_for_status()
            return response.json().get("response", "")
