from __future__ import annotations

from pydantic import BaseModel, Field


class ModelPreset(BaseModel):
    id: int
    name: str
    label: str
    role: str


class ChatTurn(BaseModel):
    role: str
    content: str


class PromptBundle(BaseModel):
    system: str = ""
    turns: list[ChatTurn] = Field(default_factory=list)


class ModelConfig(BaseModel):
    name: str
    base_url: str = "http://localhost:11434"
    temperature: float = 0.2


class RoleModelSelection(BaseModel):
    planner: int = 1
    coder: int = 2
    researcher: int = 3
    reviewer: int = 4


class ResearchSource(BaseModel):
    source_type: str = "offline"
    title: str
    url: str | None = None
    excerpt: str = ""


class ResearchNote(BaseModel):
    summary: str
    sources: list[ResearchSource] = Field(default_factory=list)
