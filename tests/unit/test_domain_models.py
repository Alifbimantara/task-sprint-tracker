"""Unit tests for Task and Sprint domain models, invariants, and state machines."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

import pytest

from task_tracker.domain.enums import SprintStatus, TaskPriority, TaskStatus
from task_tracker.domain.exceptions import InvalidStateTransitionError, ValidationError
from task_tracker.domain.models import Sprint, Task


@pytest.mark.unit
class TestTaskDomainModel:
    def test_valid_task_creation_and_normalization(self) -> None:
        now = datetime(2026, 12, 1, 9, 0, tzinfo=UTC)
        task = Task(
            id=" TASK-001 ",
            title="  Implement SOLID architecture  ",
            priority=TaskPriority.HIGH,
            story_points=5,
            assignee="  Alif  ",
            created_at=now,
            updated_at=now,
        )

        assert task.id == "TASK-001"
        assert task.title == "Implement SOLID architecture"
        assert task.assignee == "Alif"
        assert task.status == TaskStatus.TODO
        assert task.priority.weight == 3

    @pytest.mark.parametrize(
        ("kwargs", "expected_msg"),
        [
            ({"id": "   ", "title": "Valid"}, "Task id"),
            ({"id": "TASK-1", "title": "   "}, "Task title"),
            ({"id": "TASK-1", "title": "Valid", "story_points": 0}, "Story points"),
            ({"id": "TASK-1", "title": "Valid", "story_points": 22}, "Story points"),
            ({"id": "TASK-1", "title": "Valid", "story_points": True}, "Story points"),
            ({"id": "TASK-1", "title": "Valid", "assignee": "   "}, "Assignee"),
        ],
    )
    def test_task_validation_rejects_invalid_inputs(
        self, kwargs: dict[str, object], expected_msg: str
    ) -> None:
        with pytest.raises(ValidationError, match=expected_msg):
            Task(**kwargs)  # type: ignore[arg-type]

    def test_valid_full_task_lifecycle_records_completion_time(self) -> None:
        t0 = datetime(2026, 12, 1, 9, 0, tzinfo=UTC)
        task = Task(id="TASK-001", title="Build API", created_at=t0, updated_at=t0)

        task.transition_to(TaskStatus.IN_PROGRESS, t0 + timedelta(hours=1))
        task.transition_to(TaskStatus.BLOCKED, t0 + timedelta(hours=2))
        task.transition_to(TaskStatus.IN_PROGRESS, t0 + timedelta(hours=3))
        task.transition_to(TaskStatus.IN_REVIEW, t0 + timedelta(hours=4))
        done_time = t0 + timedelta(hours=5)
        task.transition_to(TaskStatus.DONE, done_time)

        assert task.status == TaskStatus.DONE
        assert task.completed_at == done_time
        assert task.updated_at == done_time

    @pytest.mark.parametrize(
        ("start_status", "target_status"),
        [
            (TaskStatus.TODO, TaskStatus.DONE),
            (TaskStatus.TODO, TaskStatus.IN_REVIEW),
            (TaskStatus.TODO, TaskStatus.BLOCKED),
            (TaskStatus.IN_PROGRESS, TaskStatus.DONE),
            (TaskStatus.BLOCKED, TaskStatus.DONE),
            (TaskStatus.DONE, TaskStatus.TODO),
            (TaskStatus.DONE, TaskStatus.IN_PROGRESS),
        ],
    )
    def test_invalid_task_transitions_raise_error(
        self, start_status: TaskStatus, target_status: TaskStatus
    ) -> None:
        now = datetime(2026, 12, 1, 9, 0, tzinfo=UTC)
        task = Task(id="TASK-001", title="State check", status=start_status)

        with pytest.raises(InvalidStateTransitionError):
            task.transition_to(target_status, now)

    def test_assign_and_unassign_rules(self) -> None:
        now = datetime(2026, 12, 1, 9, 0, tzinfo=UTC)
        task = Task(id="TASK-001", title="Assignable")

        task.assign("  Budi ", now)
        assert task.assignee == "Budi"

        task.assign(None, now)
        assert task.assignee is None

        with pytest.raises(ValidationError):
            task.assign("   ", now)

        done_task = Task(id="TASK-002", title="Finished", status=TaskStatus.DONE)
        with pytest.raises(InvalidStateTransitionError):
            done_task.assign("Alif", now)

    def test_overdue_detection_excludes_done_tasks(self) -> None:
        now = datetime(2026, 12, 5, 12, 0, tzinfo=UTC)
        past = now - timedelta(days=1)
        future = now + timedelta(days=1)

        overdue_task = Task(id="TASK-1", title="Late", due_date=past)
        done_past_task = Task(id="TASK-2", title="Done", status=TaskStatus.DONE, due_date=past)
        upcoming_task = Task(id="TASK-3", title="On time", due_date=future)
        no_due_task = Task(id="TASK-4", title="No deadline")

        assert overdue_task.is_overdue(now) is True
        assert done_past_task.is_overdue(now) is False
        assert upcoming_task.is_overdue(now) is False
        assert no_due_task.is_overdue(now) is False

    def test_task_serialization_roundtrip_and_naive_datetime_handling(self) -> None:
        naive = datetime(2026, 12, 1, 9, 0)
        task = Task(
            id="TASK-009",
            title="Roundtrip",
            description="Serialize cleanly",
            priority=TaskPriority.CRITICAL,
            story_points=8,
            due_date=naive,
            created_at=naive,
            updated_at=naive,
        )
        restored = Task.from_dict(task.to_dict())

        assert restored == task
        assert restored.created_at.tzinfo == UTC
        assert restored.priority.weight == 4


@pytest.mark.unit
class TestSprintDomainModel:
    def test_sprint_lifecycle_valid_and_invalid_transitions(self) -> None:
        t0 = datetime(2026, 12, 1, 9, 0, tzinfo=UTC)
        sprint = Sprint(id="SPRINT-001", name=" Sprint 1 ", capacity_points=20, goal="MVP")

        assert sprint.name == "Sprint 1"
        assert sprint.status == SprintStatus.PLANNED

        with pytest.raises(InvalidStateTransitionError):
            sprint.complete(t0)

        sprint.start(t0)
        assert sprint.status == SprintStatus.ACTIVE
        assert sprint.started_at == t0

        with pytest.raises(InvalidStateTransitionError):
            sprint.start(t0)

        t1 = t0 + timedelta(days=14)
        sprint.complete(t1)
        assert sprint.status == SprintStatus.COMPLETED
        assert sprint.completed_at == t1

        with pytest.raises(InvalidStateTransitionError):
            sprint.complete(t1)

    @pytest.mark.parametrize(
        ("kwargs", "expected_msg"),
        [
            ({"id": "", "name": "S1", "capacity_points": 10}, "Sprint id"),
            ({"id": "S-1", "name": "   ", "capacity_points": 10}, "Sprint name"),
            ({"id": "S-1", "name": "S1", "capacity_points": 0}, "capacity_points"),
            ({"id": "S-1", "name": "S1", "capacity_points": -5}, "capacity_points"),
            ({"id": "S-1", "name": "S1", "capacity_points": False}, "capacity_points"),
        ],
    )
    def test_sprint_validation_errors(self, kwargs: dict[str, object], expected_msg: str) -> None:
        with pytest.raises(ValidationError, match=expected_msg):
            Sprint(**kwargs)  # type: ignore[arg-type]

    def test_sprint_serialization_roundtrip(self) -> None:
        t0 = datetime(2026, 12, 1, 9, 0, tzinfo=UTC)
        sprint = Sprint(id="SPRINT-001", name="Sprint 1", capacity_points=13, created_at=t0)
        sprint.start(t0 + timedelta(hours=1))
        restored = Sprint.from_dict(sprint.to_dict())
        assert restored == sprint
