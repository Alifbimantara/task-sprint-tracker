"""Domain entities and read models encapsulating core business invariants (SRP)."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any

from task_tracker.domain.enums import SprintStatus, TaskPriority, TaskStatus
from task_tracker.domain.exceptions import InvalidStateTransitionError, ValidationError

MIN_STORY_POINTS = 1
MAX_STORY_POINTS = 21

ALLOWED_TASK_TRANSITIONS: dict[TaskStatus, frozenset[TaskStatus]] = {
    TaskStatus.TODO: frozenset({TaskStatus.IN_PROGRESS}),
    TaskStatus.IN_PROGRESS: frozenset({TaskStatus.IN_REVIEW, TaskStatus.BLOCKED, TaskStatus.TODO}),
    TaskStatus.BLOCKED: frozenset({TaskStatus.IN_PROGRESS, TaskStatus.TODO}),
    TaskStatus.IN_REVIEW: frozenset({TaskStatus.DONE, TaskStatus.IN_PROGRESS}),
    TaskStatus.DONE: frozenset(),
}


def _parse_datetime(value: str | None) -> datetime | None:
    """Parse an ISO-8601 string into an aware UTC datetime."""
    if value is None:
        return None
    parsed = datetime.fromisoformat(value)
    if parsed.tzinfo is None:
        return parsed.replace(tzinfo=UTC)
    return parsed


def _ensure_aware(dt: datetime) -> datetime:
    """Normalize naive datetimes to UTC to avoid comparison errors."""
    if dt.tzinfo is None:
        return dt.replace(tzinfo=UTC)
    return dt


@dataclass
class Task:
    """Represents a trackable unit of work within a backlog or sprint."""

    id: str
    title: str
    description: str = ""
    priority: TaskPriority = TaskPriority.MEDIUM
    story_points: int = 1
    status: TaskStatus = TaskStatus.TODO
    assignee: str | None = None
    sprint_id: str | None = None
    due_date: datetime | None = None
    created_at: datetime = field(default_factory=lambda: datetime.now(UTC))
    updated_at: datetime = field(default_factory=lambda: datetime.now(UTC))
    completed_at: datetime | None = None

    def __post_init__(self) -> None:
        if not isinstance(self.id, str) or not self.id.strip():
            raise ValidationError("Task id must be a non-empty string.")
        self.id = self.id.strip()

        if not isinstance(self.title, str) or not self.title.strip():
            raise ValidationError("Task title must be a non-empty string.")
        self.title = self.title.strip()

        if (
            isinstance(self.story_points, bool)
            or not isinstance(self.story_points, int)
            or not (MIN_STORY_POINTS <= self.story_points <= MAX_STORY_POINTS)
        ):
            raise ValidationError(
                f"Story points must be an integer between {MIN_STORY_POINTS} "
                f"and {MAX_STORY_POINTS}."
            )

        if self.assignee is not None:
            if not isinstance(self.assignee, str) or not self.assignee.strip():
                raise ValidationError("Assignee must be a non-empty string when provided.")
            self.assignee = self.assignee.strip()

        self.created_at = _ensure_aware(self.created_at)
        self.updated_at = _ensure_aware(self.updated_at)
        if self.due_date is not None:
            self.due_date = _ensure_aware(self.due_date)
        if self.completed_at is not None:
            self.completed_at = _ensure_aware(self.completed_at)

    def assign(self, assignee: str | None, now: datetime) -> None:
        """Assign or unassign a team member unless the task is already completed."""
        if self.status == TaskStatus.DONE:
            raise InvalidStateTransitionError("Cannot reassign a task that is already DONE.")
        if assignee is not None:
            if not isinstance(assignee, str) or not assignee.strip():
                raise ValidationError("Assignee must be a non-empty string when provided.")
            self.assignee = assignee.strip()
        else:
            self.assignee = None
        self.updated_at = _ensure_aware(now)

    def transition_to(self, new_status: TaskStatus, now: datetime) -> None:
        """Move the task to a new status following the domain state machine."""
        allowed = ALLOWED_TASK_TRANSITIONS[self.status]
        if new_status not in allowed:
            raise InvalidStateTransitionError(
                f"Invalid task transition from '{self.status.value}' to '{new_status.value}'."
            )
        aware_now = _ensure_aware(now)
        self.status = new_status
        self.updated_at = aware_now
        if new_status == TaskStatus.DONE:
            self.completed_at = aware_now

    def is_overdue(self, now: datetime) -> bool:
        """Return True if the task has a past due date and is not completed."""
        if self.due_date is None or self.status == TaskStatus.DONE:
            return False
        return self.due_date < _ensure_aware(now)

    def to_dict(self) -> dict[str, Any]:
        """Serialize task into a JSON-compatible dictionary."""
        return {
            "id": self.id,
            "title": self.title,
            "description": self.description,
            "priority": self.priority.value,
            "story_points": self.story_points,
            "status": self.status.value,
            "assignee": self.assignee,
            "sprint_id": self.sprint_id,
            "due_date": self.due_date.isoformat() if self.due_date else None,
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat(),
            "completed_at": self.completed_at.isoformat() if self.completed_at else None,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Task:
        """Reconstruct a Task entity from a serialized dictionary."""
        created_at = _parse_datetime(data["created_at"])
        updated_at = _parse_datetime(data["updated_at"])
        assert created_at is not None and updated_at is not None
        return cls(
            id=data["id"],
            title=data["title"],
            description=data.get("description", ""),
            priority=TaskPriority(data["priority"]),
            story_points=data["story_points"],
            status=TaskStatus(data["status"]),
            assignee=data.get("assignee"),
            sprint_id=data.get("sprint_id"),
            due_date=_parse_datetime(data.get("due_date")),
            created_at=created_at,
            updated_at=updated_at,
            completed_at=_parse_datetime(data.get("completed_at")),
        )


@dataclass
class Sprint:
    """Represents a time-boxed iteration with a story point capacity limit."""

    id: str
    name: str
    capacity_points: int
    status: SprintStatus = SprintStatus.PLANNED
    goal: str = ""
    created_at: datetime = field(default_factory=lambda: datetime.now(UTC))
    started_at: datetime | None = None
    completed_at: datetime | None = None

    def __post_init__(self) -> None:
        if not isinstance(self.id, str) or not self.id.strip():
            raise ValidationError("Sprint id must be a non-empty string.")
        self.id = self.id.strip()

        if not isinstance(self.name, str) or not self.name.strip():
            raise ValidationError("Sprint name must be a non-empty string.")
        self.name = self.name.strip()

        if (
            isinstance(self.capacity_points, bool)
            or not isinstance(self.capacity_points, int)
            or self.capacity_points <= 0
        ):
            raise ValidationError("Sprint capacity_points must be a positive integer.")

        self.created_at = _ensure_aware(self.created_at)
        if self.started_at is not None:
            self.started_at = _ensure_aware(self.started_at)
        if self.completed_at is not None:
            self.completed_at = _ensure_aware(self.completed_at)

    def start(self, now: datetime) -> None:
        """Transition a planned sprint into active execution."""
        if self.status != SprintStatus.PLANNED:
            raise InvalidStateTransitionError(
                f"Cannot start sprint in '{self.status.value}' status."
            )
        self.status = SprintStatus.ACTIVE
        self.started_at = _ensure_aware(now)

    def complete(self, now: datetime) -> None:
        """Complete an active sprint."""
        if self.status != SprintStatus.ACTIVE:
            raise InvalidStateTransitionError(
                f"Cannot complete sprint in '{self.status.value}' status."
            )
        self.status = SprintStatus.COMPLETED
        self.completed_at = _ensure_aware(now)

    def to_dict(self) -> dict[str, Any]:
        """Serialize sprint into a JSON-compatible dictionary."""
        return {
            "id": self.id,
            "name": self.name,
            "capacity_points": self.capacity_points,
            "status": self.status.value,
            "goal": self.goal,
            "created_at": self.created_at.isoformat(),
            "started_at": self.started_at.isoformat() if self.started_at else None,
            "completed_at": self.completed_at.isoformat() if self.completed_at else None,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Sprint:
        """Reconstruct a Sprint entity from a serialized dictionary."""
        created_at = _parse_datetime(data["created_at"])
        assert created_at is not None
        return cls(
            id=data["id"],
            name=data["name"],
            capacity_points=data["capacity_points"],
            status=SprintStatus(data["status"]),
            goal=data.get("goal", ""),
            created_at=created_at,
            started_at=_parse_datetime(data.get("started_at")),
            completed_at=_parse_datetime(data.get("completed_at")),
        )


@dataclass(frozen=True, slots=True)
class SprintReport:
    """Immutable analytical summary of a sprint's progress and health."""

    sprint_id: str
    sprint_name: str
    sprint_status: SprintStatus
    capacity_points: int
    total_tasks: int
    total_points: int
    completed_tasks: int
    completed_points: int
    completion_rate: float
    status_breakdown: dict[str, int]
    overdue_task_ids: tuple[str, ...]
    generated_at: datetime
