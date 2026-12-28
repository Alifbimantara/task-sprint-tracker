"""Segregated repository protocols separating read and write capabilities (ISP)."""

from __future__ import annotations

from typing import Protocol

from task_tracker.domain.models import Sprint, Task


class TaskReader(Protocol):
    """Read-only access to persisted Task entities (used by reporting/queries)."""

    def get_by_id(self, task_id: str) -> Task:
        """Retrieve a task by ID or raise EntityNotFoundError."""
        ...

    def list_all(self) -> list[Task]:
        """Return all stored tasks."""
        ...

    def exists(self, task_id: str) -> bool:
        """Return True if a task with the given ID exists."""
        ...


class TaskWriter(Protocol):
    """Write-only access to persist or remove Task entities."""

    def save(self, task: Task) -> None:
        """Insert or update a task."""
        ...

    def delete(self, task_id: str) -> None:
        """Delete a task by ID or raise EntityNotFoundError."""
        ...


class TaskRepository(TaskReader, TaskWriter, Protocol):
    """Combined read/write repository for Task lifecycle services."""


class SprintReader(Protocol):
    """Read-only access to persisted Sprint entities."""

    def get_by_id(self, sprint_id: str) -> Sprint:
        """Retrieve a sprint by ID or raise EntityNotFoundError."""
        ...

    def list_all(self) -> list[Sprint]:
        """Return all stored sprints."""
        ...

    def get_active_sprint(self) -> Sprint | None:
        """Return the currently active sprint, or None if none is active."""
        ...


class SprintWriter(Protocol):
    """Write-only access to persist or remove Sprint entities."""

    def save(self, sprint: Sprint) -> None:
        """Insert or update a sprint."""
        ...

    def delete(self, sprint_id: str) -> None:
        """Delete a sprint by ID or raise EntityNotFoundError."""
        ...


class SprintRepository(SprintReader, SprintWriter, Protocol):
    """Combined read/write repository for Sprint lifecycle services."""
