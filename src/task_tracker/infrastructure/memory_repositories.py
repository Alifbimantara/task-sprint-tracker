"""In-memory repository implementations strictly obeying LSP contracts."""

from __future__ import annotations

from task_tracker.domain.enums import SprintStatus
from task_tracker.domain.exceptions import EntityNotFoundError
from task_tracker.domain.models import Sprint, Task


class InMemoryTaskRepository:
    """Stores Task entities in memory using defensive copies for isolation."""

    def __init__(self) -> None:
        self._storage: dict[str, dict[str, object]] = {}

    def save(self, task: Task) -> None:
        """Persist or update a task snapshot."""
        self._storage[task.id] = task.to_dict()

    def get_by_id(self, task_id: str) -> Task:
        """Retrieve a task by ID or raise EntityNotFoundError."""
        raw = self._storage.get(task_id)
        if raw is None:
            raise EntityNotFoundError(f"Task '{task_id}' was not found.")
        return Task.from_dict(raw)

    def list_all(self) -> list[Task]:
        """Return all persisted tasks in insertion order."""
        return [Task.from_dict(raw) for raw in self._storage.values()]

    def exists(self, task_id: str) -> bool:
        """Return True if a task exists in storage."""
        return task_id in self._storage

    def delete(self, task_id: str) -> None:
        """Remove a task by ID or raise EntityNotFoundError."""
        if task_id not in self._storage:
            raise EntityNotFoundError(f"Task '{task_id}' was not found.")
        del self._storage[task_id]


class InMemorySprintRepository:
    """Stores Sprint entities in memory using defensive copies for isolation."""

    def __init__(self) -> None:
        self._storage: dict[str, dict[str, object]] = {}

    def save(self, sprint: Sprint) -> None:
        """Persist or update a sprint snapshot."""
        self._storage[sprint.id] = sprint.to_dict()

    def get_by_id(self, sprint_id: str) -> Sprint:
        """Retrieve a sprint by ID or raise EntityNotFoundError."""
        raw = self._storage.get(sprint_id)
        if raw is None:
            raise EntityNotFoundError(f"Sprint '{sprint_id}' was not found.")
        return Sprint.from_dict(raw)

    def list_all(self) -> list[Sprint]:
        """Return all persisted sprints in insertion order."""
        return [Sprint.from_dict(raw) for raw in self._storage.values()]

    def get_active_sprint(self) -> Sprint | None:
        """Return the currently active sprint or None."""
        for raw in self._storage.values():
            sprint = Sprint.from_dict(raw)
            if sprint.status == SprintStatus.ACTIVE:
                return sprint
        return None

    def delete(self, sprint_id: str) -> None:
        """Remove a sprint by ID or raise EntityNotFoundError."""
        if sprint_id not in self._storage:
            raise EntityNotFoundError(f"Sprint '{sprint_id}' was not found.")
        del self._storage[sprint_id]
