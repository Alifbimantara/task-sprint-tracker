"""Application service responsible for Sprint planning and lifecycle (SRP & DIP)."""

from __future__ import annotations

from task_tracker.domain.enums import SprintStatus, TaskStatus
from task_tracker.domain.events import DomainEvent
from task_tracker.domain.exceptions import (
    InvalidStateTransitionError,
    SprintCapacityExceededError,
    ValidationError,
)
from task_tracker.domain.models import Sprint, Task
from task_tracker.interfaces.clock import Clock
from task_tracker.interfaces.id_generator import IdGenerator
from task_tracker.interfaces.notifier import NotificationChannel
from task_tracker.interfaces.repositories import SprintRepository, TaskRepository


class SprintService:
    """Manages sprint creation, capacity-checked task assignment, activation, and completion."""

    def __init__(
        self,
        sprint_repo: SprintRepository,
        task_repo: TaskRepository,
        id_generator: IdGenerator,
        clock: Clock,
        notifier: NotificationChannel | None = None,
    ) -> None:
        self._sprint_repo = sprint_repo
        self._task_repo = task_repo
        self._id_generator = id_generator
        self._clock = clock
        self._notifier = notifier

    def create_sprint(self, name: str, capacity_points: int, *, goal: str = "") -> Sprint:
        """Create a new planned sprint with a maximum story point capacity."""
        sprint = Sprint(
            id=self._id_generator.next_id("SPRINT"),
            name=name,
            capacity_points=capacity_points,
            goal=goal,
            created_at=self._clock.now(),
        )
        self._sprint_repo.save(sprint)
        self._emit(
            "sprint.created",
            {
                "sprint_id": sprint.id,
                "name": sprint.name,
                "capacity_points": sprint.capacity_points,
            },
        )
        return sprint

    def get_sprint(self, sprint_id: str) -> Sprint:
        """Retrieve a sprint by ID."""
        return self._sprint_repo.get_by_id(sprint_id)

    def list_sprints(self) -> list[Sprint]:
        """Return all sprints ordered by creation time."""
        return sorted(self._sprint_repo.list_all(), key=lambda item: (item.created_at, item.id))

    def get_sprint_tasks(self, sprint_id: str) -> list[Task]:
        """Return all tasks currently assigned to a sprint."""
        self._sprint_repo.get_by_id(sprint_id)
        return [task for task in self._task_repo.list_all() if task.sprint_id == sprint_id]

    def get_sprint_load(self, sprint_id: str) -> int:
        """Calculate total story points currently assigned to the sprint."""
        return sum(task.story_points for task in self.get_sprint_tasks(sprint_id))

    def add_task_to_sprint(self, sprint_id: str, task_id: str) -> Task:
        """Assign a task to a sprint while enforcing capacity and state constraints."""
        sprint = self._sprint_repo.get_by_id(sprint_id)
        if sprint.status == SprintStatus.COMPLETED:
            raise InvalidStateTransitionError("Cannot add tasks to a completed sprint.")

        task = self._task_repo.get_by_id(task_id)
        if task.status == TaskStatus.DONE:
            raise InvalidStateTransitionError("Cannot add a completed task to a sprint.")

        if task.sprint_id == sprint.id:
            return task

        if task.sprint_id is not None:
            raise ValidationError(
                f"Task '{task.id}' is already assigned to sprint '{task.sprint_id}'. "
                "Remove it first before reassigning."
            )

        current_load = self.get_sprint_load(sprint.id)
        if current_load + task.story_points > sprint.capacity_points:
            raise SprintCapacityExceededError(
                f"Adding '{task.id}' ({task.story_points} pts) would exceed "
                f"sprint '{sprint.id}' capacity ({current_load}/{sprint.capacity_points} pts)."
            )

        task.sprint_id = sprint.id
        task.updated_at = self._clock.now()
        self._task_repo.save(task)
        self._emit("sprint.task_added", {"sprint_id": sprint.id, "task_id": task.id})
        return task

    def remove_task_from_sprint(self, sprint_id: str, task_id: str) -> Task:
        """Detach a task from a sprint back to the product backlog."""
        sprint = self._sprint_repo.get_by_id(sprint_id)
        if sprint.status == SprintStatus.COMPLETED:
            raise InvalidStateTransitionError("Cannot modify tasks in a completed sprint.")

        task = self._task_repo.get_by_id(task_id)
        if task.sprint_id != sprint.id:
            raise ValidationError(f"Task '{task.id}' does not belong to sprint '{sprint.id}'.")

        task.sprint_id = None
        task.updated_at = self._clock.now()
        self._task_repo.save(task)
        self._emit("sprint.task_removed", {"sprint_id": sprint.id, "task_id": task.id})
        return task

    def start_sprint(self, sprint_id: str) -> Sprint:
        """Activate a planned sprint if no other sprint is active and it contains tasks."""
        active = self._sprint_repo.get_active_sprint()
        if active is not None and active.id != sprint_id:
            raise InvalidStateTransitionError(
                f"Cannot start '{sprint_id}' while sprint '{active.id}' is still active."
            )

        sprint = self._sprint_repo.get_by_id(sprint_id)
        sprint_tasks = self.get_sprint_tasks(sprint.id)
        if not sprint_tasks:
            raise ValidationError(f"Cannot start sprint '{sprint.id}' with zero tasks.")

        sprint.start(self._clock.now())
        self._sprint_repo.save(sprint)
        self._emit("sprint.started", {"sprint_id": sprint.id, "task_count": len(sprint_tasks)})
        return sprint

    def complete_sprint(
        self, sprint_id: str, *, carryover_unfinished: bool = True
    ) -> tuple[Sprint, list[Task]]:
        """Complete an active sprint and optionally return unfinished tasks to backlog."""
        sprint = self._sprint_repo.get_by_id(sprint_id)
        now = self._clock.now()
        sprint.complete(now)
        self._sprint_repo.save(sprint)

        carried_over: list[Task] = []
        if carryover_unfinished:
            for task in self.get_sprint_tasks(sprint.id):
                if task.status != TaskStatus.DONE:
                    task.sprint_id = None
                    task.updated_at = now
                    self._task_repo.save(task)
                    carried_over.append(task)

        self._emit(
            "sprint.completed",
            {"sprint_id": sprint.id, "carryover_count": len(carried_over)},
        )
        return sprint, carried_over

    def _emit(self, name: str, payload: dict[str, object]) -> None:
        if self._notifier is not None:
            self._notifier.notify(
                DomainEvent(name=name, occurred_at=self._clock.now(), payload=payload)
            )
