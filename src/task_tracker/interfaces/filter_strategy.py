"""Abstract filter contract supporting Open/Closed task querying (OCP)."""

from __future__ import annotations

from abc import ABC, abstractmethod

from task_tracker.domain.models import Task


class TaskFilter(ABC):
    """Specification interface for evaluating whether a task satisfies a criterion."""

    @abstractmethod
    def matches(self, task: Task) -> bool:
        """Return True if the task satisfies this filter criterion."""
