"""Unit tests for composable TaskFilter specifications and OCP extensibility."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

import pytest

from task_tracker.domain.enums import TaskPriority, TaskStatus
from task_tracker.domain.models import Task
from task_tracker.interfaces.filter_strategy import TaskFilter
from task_tracker.strategies.task_filters import (
    AndFilter,
    AssigneeFilter,
    NotFilter,
    OrFilter,
    OverdueFilter,
    PriorityFilter,
    SprintFilter,
    StatusFilter,
)


class MinStoryPointsFilter(TaskFilter):
    """Custom external filter proving OCP: extends querying without modifying TaskService."""

    def __init__(self, minimum: int) -> None:
        self._minimum = minimum

    def matches(self, task: Task) -> bool:
        return task.story_points >= self._minimum


@pytest.mark.unit
class TestTaskFilters:
    def test_individual_and_composite_filters(self) -> None:
        now = datetime(2026, 12, 10, 9, 0, tzinfo=UTC)
        tasks = [
            Task(
                id="TASK-001",
                title="Urgent backend fix",
                priority=TaskPriority.CRITICAL,
                story_points=8,
                status=TaskStatus.IN_PROGRESS,
                assignee="Alif",
                sprint_id="SPRINT-001",
                due_date=now - timedelta(days=2),
            ),
            Task(
                id="TASK-002",
                title="Completed past task",
                priority=TaskPriority.HIGH,
                story_points=5,
                status=TaskStatus.DONE,
                assignee="Alif",
                sprint_id="SPRINT-001",
                due_date=now - timedelta(days=1),
            ),
            Task(
                id="TASK-003",
                title="Backlog cleanup",
                priority=TaskPriority.LOW,
                story_points=2,
                status=TaskStatus.TODO,
                assignee=None,
                sprint_id=None,
                due_date=now + timedelta(days=3),
            ),
        ]

        assert [t.id for t in tasks if StatusFilter(TaskStatus.DONE).matches(t)] == ["TASK-002"]
        assert [t.id for t in tasks if PriorityFilter(TaskPriority.LOW).matches(t)] == ["TASK-003"]
        assert [t.id for t in tasks if AssigneeFilter("alif").matches(t)] == [
            "TASK-001",
            "TASK-002",
        ]
        assert [t.id for t in tasks if SprintFilter(None).matches(t)] == ["TASK-003"]
        assert [t.id for t in tasks if OverdueFilter(now).matches(t)] == ["TASK-001"]

        # Composite AND: Alif's overdue tasks (US-04 AC-04.1 & AC-04.2)
        alif_overdue = AndFilter(AssigneeFilter("ALIF"), OverdueFilter(now))
        assert [t.id for t in tasks if alif_overdue.matches(t)] == ["TASK-001"]

        # Composite OR + NOT
        high_or_backlog = OrFilter(
            PriorityFilter(TaskPriority.CRITICAL),
            SprintFilter(None),
        )
        assert [t.id for t in tasks if high_or_backlog.matches(t)] == ["TASK-001", "TASK-003"]

        not_done = NotFilter(StatusFilter(TaskStatus.DONE))
        assert [t.id for t in tasks if not_done.matches(t)] == ["TASK-001", "TASK-003"]

        # Custom OCP filter extension
        heavy = MinStoryPointsFilter(5)
        assert [t.id for t in tasks if heavy.matches(t)] == ["TASK-001", "TASK-002"]
