"""Unit tests for SprintService verifying US-05 and US-06."""

from __future__ import annotations

import pytest

from task_tracker.domain.enums import SprintStatus, TaskStatus
from task_tracker.domain.exceptions import (
    InvalidStateTransitionError,
    SprintCapacityExceededError,
    ValidationError,
)
from task_tracker.infrastructure.notifiers import InMemoryNotifier
from task_tracker.services.sprint_service import SprintService
from task_tracker.services.task_service import TaskService


@pytest.mark.unit
class TestSprintService:
    def test_capacity_enforcement_and_task_assignment(
        self,
        task_service: TaskService,
        sprint_service: SprintService,
    ) -> None:
        sprint = sprint_service.create_sprint("Sprint 1", capacity_points=13, goal="Core MVP")
        t1 = task_service.create_task("Feature A", story_points=8)
        t2 = task_service.create_task("Feature B", story_points=5)
        t3 = task_service.create_task("Feature C", story_points=3)

        sprint_service.add_task_to_sprint(sprint.id, t1.id)
        # Adding same task twice is idempotent
        sprint_service.add_task_to_sprint(sprint.id, t1.id)
        sprint_service.add_task_to_sprint(sprint.id, t2.id)

        assert sprint_service.get_sprint_load(sprint.id) == 13
        assert len(sprint_service.list_sprints()) == 1

        # Adding 3 more points exceeds 13 capacity (US-05 AC-05.2)
        with pytest.raises(SprintCapacityExceededError):
            sprint_service.add_task_to_sprint(sprint.id, t3.id)

        assert task_service.get_task(t3.id).sprint_id is None

        # Removing a task frees capacity
        sprint_service.remove_task_from_sprint(sprint.id, t2.id)
        assert sprint_service.get_sprint_load(sprint.id) == 8
        sprint_service.add_task_to_sprint(sprint.id, t3.id)
        assert sprint_service.get_sprint_load(sprint.id) == 11

    def test_task_cannot_belong_to_two_sprints_simultaneously(
        self,
        task_service: TaskService,
        sprint_service: SprintService,
    ) -> None:
        s1 = sprint_service.create_sprint("Sprint 1", capacity_points=10)
        s2 = sprint_service.create_sprint("Sprint 2", capacity_points=10)
        t1 = task_service.create_task("Shared task", story_points=3)

        sprint_service.add_task_to_sprint(s1.id, t1.id)

        with pytest.raises(ValidationError, match="already assigned"):
            sprint_service.add_task_to_sprint(s2.id, t1.id)

        with pytest.raises(ValidationError, match="does not belong"):
            sprint_service.remove_task_from_sprint(s2.id, t1.id)

    def test_start_sprint_rules_single_active_and_non_empty(
        self,
        task_service: TaskService,
        sprint_service: SprintService,
    ) -> None:
        s1 = sprint_service.create_sprint("Sprint 1", capacity_points=10)
        s2 = sprint_service.create_sprint("Sprint 2", capacity_points=10)

        # Cannot start an empty sprint
        with pytest.raises(ValidationError, match="zero tasks"):
            sprint_service.start_sprint(s1.id)

        t1 = task_service.create_task("Task 1", story_points=3)
        t2 = task_service.create_task("Task 2", story_points=5)
        sprint_service.add_task_to_sprint(s1.id, t1.id)
        sprint_service.add_task_to_sprint(s2.id, t2.id)

        started = sprint_service.start_sprint(s1.id)
        assert started.status == SprintStatus.ACTIVE

        # Second active sprint must be rejected (US-06 AC-06.2)
        with pytest.raises(InvalidStateTransitionError, match="still active"):
            sprint_service.start_sprint(s2.id)

    def test_complete_sprint_carries_over_unfinished_tasks_and_locks_sprint(
        self,
        task_service: TaskService,
        sprint_service: SprintService,
        spy_notifier: InMemoryNotifier,
    ) -> None:
        sprint = sprint_service.create_sprint("Sprint 1", capacity_points=15)
        done_task = task_service.create_task("Completed work", story_points=5)
        wip_task = task_service.create_task("In progress work", story_points=8)

        sprint_service.add_task_to_sprint(sprint.id, done_task.id)
        sprint_service.add_task_to_sprint(sprint.id, wip_task.id)
        sprint_service.start_sprint(sprint.id)

        task_service.transition_task(done_task.id, TaskStatus.IN_PROGRESS)
        task_service.transition_task(done_task.id, TaskStatus.IN_REVIEW)
        task_service.transition_task(done_task.id, TaskStatus.DONE)
        task_service.transition_task(wip_task.id, TaskStatus.IN_PROGRESS)

        completed, carried_over = sprint_service.complete_sprint(sprint.id)

        assert completed.status == SprintStatus.COMPLETED
        assert [t.id for t in carried_over] == [wip_task.id]
        assert task_service.get_task(done_task.id).sprint_id == sprint.id
        assert task_service.get_task(wip_task.id).sprint_id is None
        assert spy_notifier.events[-1].name == "sprint.completed"
        assert spy_notifier.events[-1].payload["carryover_count"] == 1

        # Completed sprint cannot accept or remove tasks
        new_task = task_service.create_task("Latecomer", story_points=2)
        with pytest.raises(InvalidStateTransitionError):
            sprint_service.add_task_to_sprint(sprint.id, new_task.id)
        with pytest.raises(InvalidStateTransitionError):
            sprint_service.remove_task_from_sprint(sprint.id, done_task.id)

    def test_cannot_add_already_done_task_to_sprint(
        self,
        task_service: TaskService,
        sprint_service: SprintService,
    ) -> None:
        sprint = sprint_service.create_sprint("Sprint 1", capacity_points=10)
        task = task_service.create_task("Already done", story_points=2)
        task_service.transition_task(task.id, TaskStatus.IN_PROGRESS)
        task_service.transition_task(task.id, TaskStatus.IN_REVIEW)
        task_service.transition_task(task.id, TaskStatus.DONE)

        with pytest.raises(InvalidStateTransitionError, match="completed task"):
            sprint_service.add_task_to_sprint(sprint.id, task.id)
