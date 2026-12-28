"""Enumerations representing domain states and priorities."""

from __future__ import annotations

from enum import StrEnum


class TaskStatus(StrEnum):
    """Lifecycle states of a task."""

    TODO = "todo"
    IN_PROGRESS = "in_progress"
    BLOCKED = "blocked"
    IN_REVIEW = "in_review"
    DONE = "done"


class TaskPriority(StrEnum):
    """Relative urgency levels for prioritizing tasks."""

    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"

    @property
    def weight(self) -> int:
        """Return numeric weight for deterministic priority sorting."""
        weights = {
            TaskPriority.LOW: 1,
            TaskPriority.MEDIUM: 2,
            TaskPriority.HIGH: 3,
            TaskPriority.CRITICAL: 4,
        }
        return weights[self]


class SprintStatus(StrEnum):
    """Lifecycle states of a sprint."""

    PLANNED = "planned"
    ACTIVE = "active"
    COMPLETED = "completed"
