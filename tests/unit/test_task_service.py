"""Unit tests for TaskService verifying US-01 through US-04."""

from __future__ import annotations

from datetime import timedelta

import pytest

from task_tracker.domain.enums import TaskPriority, TaskStatus
from task_tracker.domain.exceptions import (
    EntityNotFoundError,
    InvalidStateTransitionError,
    ValidationError,
)
from task_tracker.infrastructure.clock import FixedClock
from task_tracker.infrastructure.notifiers import InMemoryNotifier
from task_tracker.services.task_service import TaskService
from task_tracker.strategies.task_filters import AndFilter, AssigneeFilter, OverdueFilter


@pytest.mark.unit
class TestTaskService:
    def test_create_list_get_and_emit_event(
        self,
        task_service: TaskService,
        spy_notifier: InMemoryNotifier,
    ) -> None:
        t1 = task_service.create_task("Low task", priority=TaskPriority.LOW, story_points=2)
        t2 = task_service.create_task(
            "Critical fix", priority=TaskPriority.CRITICAL, story_points=5
        )

        assert t1.id == "TASK-001"
        assert t2.id == "TASK-002"
        assert task_service.get_task("TASK-001").title == "Low task"

        # Sorted by priority descending
        ordered = task_service.list_tasks()
        assert [t.id for t in ordered] == ["TASK-002", "TASK-001"]
        assert [e.name for e in spy_notifier.events] == ["task.created", "task.created"]

    def test_create_task_rejects_invalid_input(self, task_service: TaskService) -> None:
        with pytest.raises(ValidationError):
            task_service.create_task("   ", story_points=3)

        with pytest.raises(ValidationError):
            task_service.create_task("Too big", story_points=34)

    def test_assign_and_transition_lifecycle(
        self,
        task_service: TaskService,
        fixed_clock: FixedClock,
        spy_notifier: InMemoryNotifier,
    ) -> None:
        task = task_service.create_task("Implement auth", story_points=5)
        assigned = task_service.assign_task(task.id, "Alif")
        assert assigned.assignee == "Alif"

        fixed_clock.advance(timedelta(hours=1))
        task_service.transition_task(task.id, TaskStatus.IN_PROGRESS)
        task_service.transition_task(task.id, TaskStatus.IN_REVIEW)
        done = task_service.transition_task(task.id, TaskStatus.DONE)

        assert done.status == TaskStatus.DONE
        assert done.completed_at == fixed_clock.now()
        assert spy_notifier.events[-1].name == "task.status_changed"
        assert spy_notifier.events[-1].payload["to"] == "done"

        # Reassigning a DONE task must fail (US-02 AC-02.2)
        with pytest.raises(InvalidStateTransitionError):
            task_service.assign_task(task.id, "Budi")

    def test_invalid_transition_does_not_mutate_persisted_state(
        self, task_service: TaskService
    ) -> None:
        task = task_service.create_task("Strict workflow")

        with pytest.raises(InvalidStateTransitionError):
            task_service.transition_task(task.id, TaskStatus.DONE)

        assert task_service.get_task(task.id).status == TaskStatus.TODO

    def test_filter_tasks_with_composite_strategy(
        self,
        task_service: TaskService,
        fixed_clock: FixedClock,
    ) -> None:
        past = fixed_clock.now() - timedelta(days=1)
        future = fixed_clock.now() + timedelta(days=2)

        t1 = task_service.create_task("Late Alif", assignee="Alif", due_date=past)
        t2 = task_service.create_task("Done Alif", assignee="Alif", due_date=past)
        task_service.create_task("On time Alif", assignee="Alif", due_date=future)
        task_service.create_task("Late Budi", assignee="Budi", due_date=past)

        task_service.transition_task(t2.id, TaskStatus.IN_PROGRESS)
        task_service.transition_task(t2.id, TaskStatus.IN_REVIEW)
        task_service.transition_task(t2.id, TaskStatus.DONE)

        result = task_service.filter_tasks(
            AndFilter(AssigneeFilter("Alif"), OverdueFilter(fixed_clock.now()))
        )
        assert [t.id for t in result] == [t1.id]

    def test_delete_task_and_missing_task_error(
        self, task_service: TaskService, spy_notifier: InMemoryNotifier
    ) -> None:
        task = task_service.create_task("Temporary task")
        task_service.delete_task(task.id)

        assert spy_notifier.events[-1].name == "task.deleted"
        with pytest.raises(EntityNotFoundError):
            task_service.get_task(task.id)
