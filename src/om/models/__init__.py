"""Model adapters for om."""

from om.models.ollama import OllamaClient
from om.models.types import ChatTurn, ModelConfig, ModelPreset, PromptBundle, ResearchNote, ResearchSource, RoleModelSelection

__all__ = [
    "ChatTurn",
    "ModelConfig",
    "ModelPreset",
    "OllamaClient",
    "PromptBundle",
    "ResearchNote",
    "ResearchSource",
    "RoleModelSelection",
]
