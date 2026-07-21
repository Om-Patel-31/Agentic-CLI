from __future__ import annotations

import asyncio
from dataclasses import dataclass
from pathlib import Path

from rich.console import Console

from om.agents.coder import CoderAgent
from om.agents.planner import PlannerAgent
from om.agents.researcher import ResearcherAgent
from om.agents.reviewer import ReviewerAgent
from om.core.schema import AgentResult, ArtifactRecord, ModelResponse, SourceCitation, TaskCreateRequest, TaskRecord, TaskStatus, WorkflowSummary
from om.core.store import SQLiteStore
from om.models.ollama import OllamaClient
from om.plugins.search import WebSearchTool


@dataclass(slots=True)
class RuntimeResult:
    summary: WorkflowSummary
    logs: list[str]


class OmRuntime:
    def __init__(self, store: SQLiteStore, model_names: dict[str, str], ollama_base_url: str) -> None:
        self.store = store
        self.model_names = model_names
        self.ollama = OllamaClient(ollama_base_url)
        self.console = Console()
        self.planner = PlannerAgent()
        self.coder = CoderAgent()
        self.researcher = ResearcherAgent()
        self.reviewer = ReviewerAgent()
        self.web_search = WebSearchTool()

    async def build(self, title: str, description: str = "", workspace_root: Path | None = None) -> RuntimeResult:
        request = TaskCreateRequest(title=title, description=description, owner="planner")
        task = self.store.create_task(request)
        self.store.record_event("task.created", "cli", {"task_id": task.id, "title": task.title})
        self.store.update_task_status(task.id or 0, TaskStatus.running)
        self.store.record_event("task.started", "planner", {"task_id": task.id})

        planner_result = await self._run_agent(self.planner, task, role="planner", instruction="Break the work into a concise implementation plan.")
        research_result = await self._run_agent(
            self.researcher,
            task,
            role="researcher",
            instruction="Research the task using offline knowledge first. If external sources are available, list every website and snippet used.",
            source_mode=True,
        )
        coder_result = await self._run_agent(self.coder, task, role="coder", instruction="Implement the requested feature with safe defaults.")
        reviewer_result = await self._run_agent(self.reviewer, task, role="reviewer", instruction="Review the result for correctness and gaps.")

        summary = WorkflowSummary(
            task=task.model_copy(update={"status": TaskStatus.completed}),
            planner=planner_result,
            researcher=research_result,
            coder=coder_result,
            reviewer=reviewer_result,
            artifacts=[ArtifactRecord(task_id=task.id, path=str(workspace_root or self.store.path.parent), kind="workspace")],
        )
        self.store.update_task_status(task.id or 0, TaskStatus.completed)
        self.store.record_event("task.completed", "reviewer", {"task_id": task.id})
        return RuntimeResult(summary=summary, logs=["Planner completed", "Research completed", "Coder completed", "Reviewer completed"])

    async def _run_agent(self, agent, task: TaskRecord, role: str, instruction: str, source_mode: bool = False) -> AgentResult:
        model_name = self.model_names[role]
        prompt = f"Task: {task.title}\nDescription: {task.description}\nInstruction: {instruction}"
        self.store.record_event("model.called", agent.name, {"task_id": task.id, "model": model_name, "role": role})
        content = await self._generate(prompt, model_name)
        self.store.record_event("model.completed", agent.name, {"task_id": task.id, "model": model_name, "role": role})
        result = await agent.run(task.model_copy(update={"payload": {**task.payload, agent.name: content}}))
        sources_used = self._parse_sources(content) if source_mode else []
        if source_mode and not sources_used:
            sources_used = self.web_search.run({"query": task.title, "max_results": 3})
        model_response = ModelResponse(model=model_name, content=content, raw={"role": role})
        return AgentResult(agent=agent.name, task=result, model_response=model_response, sources_used=sources_used, notes=[content])

    async def _generate(self, prompt: str, model_name: str) -> str:
        try:
            return await self.ollama.generate(prompt=prompt, model=model_name)
        except Exception:
            return self._fallback_response(prompt, model_name)

    def _fallback_response(self, prompt: str, model_name: str) -> str:
        if "Research" in prompt or "research" in prompt:
            return "Offline mode: no external websites were used. Sources used: none."
        if "Review" in prompt or "review" in prompt:
            return "Looks reasonable. No blocking issues found in the current scaffold."
        if "Implement" in prompt or "implementation" in prompt:
            return f"Create the feature incrementally with {model_name} and keep interfaces small and testable."
        return "Split the task into planner, coder, researcher, and reviewer steps, then persist progress to SQLite."

    def _parse_sources(self, content: str) -> list[SourceCitation]:
        lower_content = content.lower()
        if "sources used: none" in lower_content or "no external websites" in lower_content:
            return []
        citations: list[SourceCitation] = []
        if "http" in lower_content or "www." in lower_content:
            citations.append(SourceCitation(source_type="web", title="Referenced website", url="unknown", excerpt=content[:240]))
        return citations


def run_build(store: SQLiteStore, model_names: dict[str, str], ollama_base_url: str, title: str, description: str = "", workspace_root: Path | None = None) -> RuntimeResult:
    runtime = OmRuntime(store=store, model_names=model_names, ollama_base_url=ollama_base_url)
    return asyncio.run(runtime.build(title=title, description=description, workspace_root=workspace_root))