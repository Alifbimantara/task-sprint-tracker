"""Application service responsible strictly for Task lifecycle operations (SRP & DIP)."""

from __future__ import annotations

from datetime import datetime

from task_tracker.domain.enums import TaskPriority, TaskStatus
from task_tracker.domain.events import DomainEvent
from task_tracker.domain.models import Task
from task_tracker.interfaces.clock import Clock
from task_tracker.interfaces.filter_strategy import TaskFilter
from task_tracker.interfaces.id_generator import IdGenerator
from task_tracker.interfaces.notifier import NotificationChannel
from task_tracker.interfaces.repositories import TaskRepository


class TaskService:
    """Manages task creation, assignment, status transitions, deletion, and querying."""

    def __init__(
        self,
        task_repo: TaskRepository,
        id_generator: IdGenerator,
        clock: Clock,
        notifier: NotificationChannel | None = None,
    ) -> None:
        self._task_repo = task_repo
        self._id_generator = id_generator
        self._clock = clock
        self._notifier = notifier

    def create_task(
        self,
        title: str,
        *,
        description: str = "",
        priority: TaskPriority = TaskPriority.MEDIUM,
        story_points: int = 1,
        assignee: str | None = None,
        due_date: datetime | None = None,
    ) -> Task:
        """Create and persist a new task, emitting a 'task.created' event."""
        now = self._clock.now()
        task_id = self._id_generator.next_id("TASK")
        task = Task(
            id=task_id,
            title=title,
            description=description,
            priority=priority,
            story_points=story_points,
            assignee=assignee,
            due_date=due_date,
            created_at=now,
            updated_at=now,
        )
        self._task_repo.save(task)
        self._emit(
            "task.created",
            {"task_id": task.id, "title": task.title, "priority": task.priority.value},
        )
        return task

    def get_task(self, task_id: str) -> Task:
        """Retrieve a single task by ID."""
        return self._task_repo.get_by_id(task_id)

    def list_tasks(self) -> list[Task]:
        """Return all tasks ordered by priority descending, then creation time."""
        tasks = self._task_repo.list_all()
        return sorted(tasks, key=lambda item: (-item.priority.weight, item.created_at, item.id))

    def assign_task(self, task_id: str, assignee: str | None) -> Task:
        """Assign or unassign a team member on an existing task."""
        task = self._task_repo.get_by_id(task_id)
        task.assign(assignee, self._clock.now())
        self._task_repo.save(task)
        self._emit("task.assigned", {"task_id": task.id, "assignee": task.assignee})
        return task

    def transition_task(self, task_id: str, new_status: TaskStatus) -> Task:
        """Transition a task to a new valid status."""
        task = self._task_repo.get_by_id(task_id)
        previous = task.status
        task.transition_to(new_status, self._clock.now())
        self._task_repo.save(task)
        self._emit(
            "task.status_changed",
            {"task_id": task.id, "from": previous.value, "to": new_status.value},
        )
        return task

    def delete_task(self, task_id: str) -> None:
        """Delete an existing task from storage."""
        self._task_repo.delete(task_id)
        self._emit("task.deleted", {"task_id": task_id})

    def filter_tasks(self, task_filter: TaskFilter) -> list[Task]:
        """Return all tasks satisfying the injected TaskFilter strategy (OCP)."""
        return [task for task in self.list_tasks() if task_filter.matches(task)]

    def _emit(self, name: str, payload: dict[str, object]) -> None:
        if self._notifier is not None:
            self._notifier.notify(
                DomainEvent(name=name, occurred_at=self._clock.now(), payload=payload)
            )
