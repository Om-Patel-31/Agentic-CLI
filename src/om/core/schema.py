from __future__ import annotations

from datetime import datetime, timezone
from enum import Enum
from typing import Any

from pydantic import BaseModel, Field


class TaskStatus(str, Enum):
    queued = "queued"
    running = "running"
    blocked = "blocked"
    completed = "completed"
    failed = "failed"


class MessageKind(str, Enum):
    assign = "assign"
    event = "event"
    result = "result"
    error = "error"


class EventType(str, Enum):
    task_created = "task.created"
    task_started = "task.started"
    task_completed = "task.completed"
    task_failed = "task.failed"
    model_called = "model.called"
    model_completed = "model.completed"
    tool_called = "tool.called"
    tool_completed = "tool.completed"


class BusMessage(BaseModel):
    sender: str
    receiver: str | None = None
    kind: MessageKind = MessageKind.event
    task_id: str | None = None
    status: TaskStatus = TaskStatus.queued
    payload: dict[str, Any] = Field(default_factory=dict)
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class TaskCreateRequest(BaseModel):
    title: str
    description: str = ""
    owner: str | None = None
    priority: int = 50
    payload: dict[str, Any] = Field(default_factory=dict)


class TaskRecord(BaseModel):
    id: int | None = None
    title: str
    description: str = ""
    owner: str | None = None
    status: TaskStatus = TaskStatus.queued
    priority: int = 50
    payload: dict[str, Any] = Field(default_factory=dict)
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class ModelRequest(BaseModel):
    model: str
    prompt: str
    temperature: float = 0.2
    stream: bool = False
    options: dict[str, Any] = Field(default_factory=dict)


class ModelResponse(BaseModel):
    model: str
    content: str
    raw: dict[str, Any] = Field(default_factory=dict)


class SourceCitation(BaseModel):
    source_type: str = "offline"
    title: str
    url: str | None = None
    excerpt: str = ""


class ToolCall(BaseModel):
    tool_name: str
    arguments: dict[str, Any] = Field(default_factory=dict)
    result: str | dict[str, Any] | None = None


class ArtifactRecord(BaseModel):
    task_id: int | None = None
    path: str
    kind: str
    hash: str | None = None


class AgentResult(BaseModel):
    agent: str
    task: TaskRecord
    model_response: ModelResponse | None = None
    tool_calls: list[ToolCall] = Field(default_factory=list)
    sources_used: list[SourceCitation] = Field(default_factory=list)
    notes: list[str] = Field(default_factory=list)
    success: bool = True
    error: str | None = None


class WorkflowSummary(BaseModel):
    task: TaskRecord
    planner: AgentResult | None = None
    researcher: AgentResult | None = None
    coder: AgentResult | None = None
    reviewer: AgentResult | None = None
    artifacts: list[ArtifactRecord] = Field(default_factory=list)
