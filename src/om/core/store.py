from __future__ import annotations

import json
import sqlite3
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

from om.core.schema import BusMessage, TaskCreateRequest, TaskRecord, TaskStatus


@dataclass(slots=True)
class SQLiteStore:
    path: Path

    def connect(self) -> sqlite3.Connection:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        connection = sqlite3.connect(self.path)
        connection.row_factory = sqlite3.Row
        return connection

    def initialize(self) -> None:
        with self.connect() as connection:
            connection.executescript(
                """
                CREATE TABLE IF NOT EXISTS tasks (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    title TEXT NOT NULL,
                    description TEXT NOT NULL DEFAULT '',
                    owner TEXT,
                    status TEXT NOT NULL,
                    priority INTEGER NOT NULL DEFAULT 50,
                    payload TEXT NOT NULL DEFAULT '{}',
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS messages (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    sender TEXT NOT NULL,
                    receiver TEXT,
                    kind TEXT NOT NULL,
                    task_id TEXT,
                    status TEXT NOT NULL,
                    payload TEXT NOT NULL DEFAULT '{}',
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS events (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    type TEXT NOT NULL,
                    source TEXT NOT NULL,
                    data TEXT NOT NULL DEFAULT '{}',
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS artifacts (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    task_id TEXT,
                    path TEXT NOT NULL,
                    kind TEXT NOT NULL,
                    hash TEXT,
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS notes (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    scope TEXT NOT NULL,
                    body TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );
                """
            )
            columns = {row[1] for row in connection.execute("PRAGMA table_info(tasks)")}
            if "description" not in columns:
                connection.execute("ALTER TABLE tasks ADD COLUMN description TEXT NOT NULL DEFAULT ''")

    def record_event(self, event_type: str, source: str, data: dict[str, object] | None = None) -> None:
        payload = json.dumps(data or {}, ensure_ascii=True)
        created_at = datetime.now(timezone.utc).isoformat()
        with self.connect() as connection:
            connection.execute(
                "INSERT INTO events(type, source, data, created_at) VALUES (?, ?, ?, ?)",
                (event_type, source, payload, created_at),
            )

    def create_task(self, request: TaskCreateRequest) -> TaskRecord:
        created_at = datetime.now(timezone.utc).isoformat()
        payload = json.dumps(request.payload, ensure_ascii=True)
        with self.connect() as connection:
            cursor = connection.execute(
                """
                INSERT INTO tasks(title, description, owner, status, priority, payload, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (request.title, request.description, request.owner, TaskStatus.queued.value, request.priority, payload, created_at),
            )
            task_id = int(cursor.lastrowid)

        return TaskRecord(
            id=task_id,
            title=request.title,
            description=request.description,
            owner=request.owner,
            status=TaskStatus.queued,
            priority=request.priority,
            payload=request.payload,
            created_at=datetime.fromisoformat(created_at),
        )

    def update_task_status(self, task_id: int, status: TaskStatus) -> None:
        with self.connect() as connection:
            connection.execute("UPDATE tasks SET status = ? WHERE id = ?", (status.value, task_id))

    def record_message(self, message: BusMessage) -> None:
        """Persist a bus message so the dashboard can show current activity."""
        with self.connect() as connection:
            connection.execute(
                """
                INSERT INTO messages(sender, receiver, kind, task_id, status, payload, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    message.sender,
                    message.receiver,
                    message.kind.value,
                    message.task_id,
                    message.status.value,
                    json.dumps(message.payload, ensure_ascii=True, default=str),
                    message.created_at.isoformat(),
                ),
            )

    def add_artifact(self, task_id: int | None, path: str, kind: str, hash_value: str | None = None) -> None:
        created_at = datetime.now(timezone.utc).isoformat()
        with self.connect() as connection:
            connection.execute(
                "INSERT INTO artifacts(task_id, path, kind, hash, created_at) VALUES (?, ?, ?, ?, ?)",
                (task_id, path, kind, hash_value, created_at),
            )

    def list_task_rows(self) -> list[sqlite3.Row]:
        with self.connect() as connection:
            rows = connection.execute("SELECT id, title, description, owner, status, priority, payload, created_at FROM tasks ORDER BY id DESC").fetchall()
        return list(rows)

    def list_recent_messages(self, limit: int = 12) -> list[sqlite3.Row]:
        with self.connect() as connection:
            rows = connection.execute(
                "SELECT sender, receiver, kind, task_id, status, created_at FROM messages ORDER BY id DESC LIMIT ?",
                (limit,),
            ).fetchall()
        return list(rows)
