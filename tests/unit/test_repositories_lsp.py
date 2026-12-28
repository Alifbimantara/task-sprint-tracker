"""LSP contract tests ensuring InMemory and JsonFile repositories behave identically."""

from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path

import pytest

from task_tracker.domain.enums import SprintStatus, TaskPriority
from task_tracker.domain.exceptions import EntityNotFoundError
from task_tracker.domain.models import Sprint, Task
from task_tracker.infrastructure.json_repositories import (
    JsonFileSprintRepository,
    JsonFileTaskRepository,
)
from task_tracker.infrastructure.memory_repositories import (
    InMemorySprintRepository,
    InMemoryTaskRepository,
)
from task_tracker.interfaces.repositories import SprintRepository, TaskRepository


@pytest.fixture(params=["memory", "json"])
def any_task_repo(request: pytest.FixtureRequest, tmp_path: Path) -> TaskRepository:
    if request.param == "memory":
        return InMemoryTaskRepository()
    return JsonFileTaskRepository(tmp_path / "store.json")


@pytest.fixture(params=["memory", "json"])
def any_sprint_repo(request: pytest.FixtureRequest, tmp_path: Path) -> SprintRepository:
    if request.param == "memory":
        return InMemorySprintRepository()
    return JsonFileSprintRepository(tmp_path / "store.json")


@pytest.mark.unit
class TestTaskRepositoryLspContract:
    def test_save_get_exists_list_and_delete(self, any_task_repo: TaskRepository) -> None:
        task = Task(
            id="TASK-001", title="Contract Test", priority=TaskPriority.HIGH, story_points=3
        )

        assert any_task_repo.exists("TASK-001") is False
        assert any_task_repo.list_all() == []

        any_task_repo.save(task)
        assert any_task_repo.exists("TASK-001") is True

        fetched = any_task_repo.get_by_id("TASK-001")
        assert fetched == task
        assert len(any_task_repo.list_all()) == 1

        # Defensive copy check: mutating retrieved instance must not alter stored state
        fetched.title = "Mutated externally"
        assert any_task_repo.get_by_id("TASK-001").title == "Contract Test"

        # Update existing entity idempotently
        task.title = "Updated Title"
        any_task_repo.save(task)
        assert any_task_repo.get_by_id("TASK-001").title == "Updated Title"

        any_task_repo.delete("TASK-001")
        assert any_task_repo.exists("TASK-001") is False
        assert any_task_repo.list_all() == []

    def test_missing_entity_raises_not_found(self, any_task_repo: TaskRepository) -> None:
        with pytest.raises(EntityNotFoundError):
            any_task_repo.get_by_id("TASK-999")

        with pytest.raises(EntityNotFoundError):
            any_task_repo.delete("TASK-999")


@pytest.mark.unit
class TestSprintRepositoryLspContract:
    def test_save_list_active_and_delete(self, any_sprint_repo: SprintRepository) -> None:
        now = datetime(2026, 12, 1, 9, 0, tzinfo=UTC)
        s1 = Sprint(id="SPRINT-001", name="Sprint 1", capacity_points=13, created_at=now)
        s2 = Sprint(id="SPRINT-002", name="Sprint 2", capacity_points=21, created_at=now)

        assert any_sprint_repo.get_active_sprint() is None

        any_sprint_repo.save(s1)
        any_sprint_repo.save(s2)
        assert len(any_sprint_repo.list_all()) == 2
        assert any_sprint_repo.get_active_sprint() is None

        s2.start(now)
        any_sprint_repo.save(s2)
        active = any_sprint_repo.get_active_sprint()
        assert active is not None
        assert active.id == "SPRINT-002"
        assert active.status == SprintStatus.ACTIVE

        any_sprint_repo.delete("SPRINT-001")
        assert len(any_sprint_repo.list_all()) == 1

    def test_missing_sprint_raises_not_found(self, any_sprint_repo: SprintRepository) -> None:
        with pytest.raises(EntityNotFoundError):
            any_sprint_repo.get_by_id("SPRINT-999")

        with pytest.raises(EntityNotFoundError):
            any_sprint_repo.delete("SPRINT-999")

    def test_shared_json_file_preserves_both_sections(self, tmp_path: Path) -> None:
        db_file = tmp_path / "shared.json"
        task_repo = JsonFileTaskRepository(db_file)
        sprint_repo = JsonFileSprintRepository(db_file)

        task_repo.save(Task(id="TASK-001", title="Shared store task"))
        sprint_repo.save(Sprint(id="SPRINT-001", name="Shared store sprint", capacity_points=10))

        assert task_repo.get_by_id("TASK-001").title == "Shared store task"
        assert sprint_repo.get_by_id("SPRINT-001").name == "Shared store sprint"
