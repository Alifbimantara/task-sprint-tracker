"""Specification-based task filters open for extension without modifying services (OCP)."""

from __future__ import annotations

from datetime import datetime

from task_tracker.domain.enums import TaskPriority, TaskStatus
from task_tracker.domain.models import Task
from task_tracker.interfaces.filter_strategy import TaskFilter


class StatusFilter(TaskFilter):
    """Matches tasks with a specific lifecycle status."""

    def __init__(self, status: TaskStatus) -> None:
        self._status = status

    def matches(self, task: Task) -> bool:
        return task.status == self._status


class PriorityFilter(TaskFilter):
    """Matches tasks with a specific priority level."""

    def __init__(self, priority: TaskPriority) -> None:
        self._priority = priority

    def matches(self, task: Task) -> bool:
        return task.priority == self._priority


class AssigneeFilter(TaskFilter):
    """Matches tasks assigned to a given team member (case-insensitive)."""

    def __init__(self, assignee: str) -> None:
        self._assignee = assignee.strip().casefold()

    def matches(self, task: Task) -> bool:
        if task.assignee is None:
            return False
        return task.assignee.strip().casefold() == self._assignee


class SprintFilter(TaskFilter):
    """Matches tasks belonging to a sprint, or backlog tasks when sprint_id is None."""

    def __init__(self, sprint_id: str | None) -> None:
        self._sprint_id = sprint_id

    def matches(self, task: Task) -> bool:
        return task.sprint_id == self._sprint_id


class OverdueFilter(TaskFilter):
    """Matches non-completed tasks whose due date precedes the reference timestamp."""

    def __init__(self, reference_time: datetime) -> None:
        self._reference_time = reference_time

    def matches(self, task: Task) -> bool:
        return task.is_overdue(self._reference_time)


class AndFilter(TaskFilter):
    """Matches only if all child filters match."""

    def __init__(self, *filters: TaskFilter) -> None:
        self._filters = filters

    def matches(self, task: Task) -> bool:
        return all(item.matches(task) for item in self._filters)


class OrFilter(TaskFilter):
    """Matches if at least one child filter matches."""

    def __init__(self, *filters: TaskFilter) -> None:
        self._filters = filters

    def matches(self, task: Task) -> bool:
        return any(item.matches(task) for item in self._filters)


class NotFilter(TaskFilter):
    """Negates the result of an inner filter."""

    def __init__(self, inner: TaskFilter) -> None:
        self._inner = inner

    def matches(self, task: Task) -> bool:
        return not self._inner.matches(task)
