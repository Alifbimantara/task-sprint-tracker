"""Atomic JSON file repository implementations (LSP-compliant with InMemory repos)."""

from __future__ import annotations

import json
import os
import tempfile
from pathlib import Path
from typing import Any

from task_tracker.domain.enums import SprintStatus
from task_tracker.domain.exceptions import EntityNotFoundError
from task_tracker.domain.models import Sprint, Task


def _read_store(file_path: Path) -> dict[str, dict[str, Any]]:
    """Read the JSON store file, returning empty sections if absent."""
    if not file_path.exists():
        return {"tasks": {}, "sprints": {}}
    raw_text = file_path.read_text(encoding="utf-8").strip()
    if not raw_text:
        return {"tasks": {}, "sprints": {}}
    data = json.loads(raw_text)
    return {
        "tasks": dict(data.get("tasks", {})),
        "sprints": dict(data.get("sprints", {})),
    }


def _atomic_write_store(file_path: Path, payload: dict[str, dict[str, Any]]) -> None:
    """Atomically write JSON data via temporary file replacement (NFR-04)."""
    file_path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(dir=file_path.parent, suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as tmp_file:
            json.dump(payload, tmp_file, indent=2, ensure_ascii=False)
            tmp_file.flush()
            os.fsync(tmp_file.fileno())
        os.replace(tmp_name, file_path)
    except Exception:
        if os.path.exists(tmp_name):
            os.unlink(tmp_name)
        raise


class JsonFileTaskRepository:
    """Persists Task entities to a JSON file using atomic writes."""

    def __init__(self, file_path: str | Path) -> None:
        self._file_path = Path(file_path)

    def save(self, task: Task) -> None:
        """Persist or update a task in the JSON file."""
        store = _read_store(self._file_path)
        store["tasks"][task.id] = task.to_dict()
        _atomic_write_store(self._file_path, store)

    def get_by_id(self, task_id: str) -> Task:
        """Retrieve a task by ID or raise EntityNotFoundError."""
        store = _read_store(self._file_path)
        raw = store["tasks"].get(task_id)
        if raw is None:
            raise EntityNotFoundError(f"Task '{task_id}' was not found.")
        return Task.from_dict(raw)

    def list_all(self) -> list[Task]:
        """Return all persisted tasks."""
        store = _read_store(self._file_path)
        return [Task.from_dict(raw) for raw in store["tasks"].values()]

    def exists(self, task_id: str) -> bool:
        """Return True if a task with the given ID exists."""
        store = _read_store(self._file_path)
        return task_id in store["tasks"]

    def delete(self, task_id: str) -> None:
        """Delete a task by ID or raise EntityNotFoundError."""
        store = _read_store(self._file_path)
        if task_id not in store["tasks"]:
            raise EntityNotFoundError(f"Task '{task_id}' was not found.")
        del store["tasks"][task_id]
        _atomic_write_store(self._file_path, store)


class JsonFileSprintRepository:
    """Persists Sprint entities to a JSON file using atomic writes."""

    def __init__(self, file_path: str | Path) -> None:
        self._file_path = Path(file_path)

    def save(self, sprint: Sprint) -> None:
        """Persist or update a sprint in the JSON file."""
        store = _read_store(self._file_path)
        store["sprints"][sprint.id] = sprint.to_dict()
        _atomic_write_store(self._file_path, store)

    def get_by_id(self, sprint_id: str) -> Sprint:
        """Retrieve a sprint by ID or raise EntityNotFoundError."""
        store = _read_store(self._file_path)
        raw = store["sprints"].get(sprint_id)
        if raw is None:
            raise EntityNotFoundError(f"Sprint '{sprint_id}' was not found.")
        return Sprint.from_dict(raw)

    def list_all(self) -> list[Sprint]:
        """Return all persisted sprints."""
        store = _read_store(self._file_path)
        return [Sprint.from_dict(raw) for raw in store["sprints"].values()]

    def get_active_sprint(self) -> Sprint | None:
        """Return the active sprint or None."""
        for sprint in self.list_all():
            if sprint.status == SprintStatus.ACTIVE:
                return sprint
        return None

    def delete(self, sprint_id: str) -> None:
        """Delete a sprint by ID or raise EntityNotFoundError."""
        store = _read_store(self._file_path)
        if sprint_id not in store["sprints"]:
            raise EntityNotFoundError(f"Sprint '{sprint_id}' was not found.")
        del store["sprints"][sprint_id]
        _atomic_write_store(self._file_path, store)
