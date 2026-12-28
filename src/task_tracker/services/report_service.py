"""Read-only reporting service demonstrating ISP, OCP, and DIP."""

from __future__ import annotations

from task_tracker.domain.enums import SprintStatus, TaskStatus
from task_tracker.domain.models import SprintReport
from task_tracker.interfaces.clock import Clock
from task_tracker.interfaces.report_exporter import ReportExporter
from task_tracker.interfaces.repositories import SprintReader, TaskReader


class ReportService:
    """Computes sprint metrics and delegates rendering to ReportExporter strategies.

    Note (ISP): This service depends exclusively on SprintReader and TaskReader
    rather than full write-capable repository interfaces.
    """

    def __init__(
        self,
        sprint_reader: SprintReader,
        task_reader: TaskReader,
        clock: Clock,
    ) -> None:
        self._sprint_reader = sprint_reader
        self._task_reader = task_reader
        self._clock = clock

    def generate_sprint_report(self, sprint_id: str) -> SprintReport:
        """Compute quantitative progress and health indicators for a sprint."""
        sprint = self._sprint_reader.get_by_id(sprint_id)
        now = self._clock.now()
        tasks = [task for task in self._task_reader.list_all() if task.sprint_id == sprint.id]

        total_tasks = len(tasks)
        total_points = sum(task.story_points for task in tasks)
        completed_tasks = sum(1 for task in tasks if task.status == TaskStatus.DONE)
        completed_points = sum(
            task.story_points for task in tasks if task.status == TaskStatus.DONE
        )
        completion_rate = (
            round((completed_points / total_points) * 100.0, 1) if total_points > 0 else 0.0
        )

        status_breakdown = {status.value: 0 for status in TaskStatus}
        for task in tasks:
            status_breakdown[task.status.value] += 1

        overdue_task_ids = tuple(sorted(task.id for task in tasks if task.is_overdue(now)))

        return SprintReport(
            sprint_id=sprint.id,
            sprint_name=sprint.name,
            sprint_status=sprint.status,
            capacity_points=sprint.capacity_points,
            total_tasks=total_tasks,
            total_points=total_points,
            completed_tasks=completed_tasks,
            completed_points=completed_points,
            completion_rate=completion_rate,
            status_breakdown=status_breakdown,
            overdue_task_ids=overdue_task_ids,
            generated_at=now,
        )

    def export_sprint_report(self, sprint_id: str, exporter: ReportExporter) -> str:
        """Generate a sprint report and render it via the supplied exporter (OCP/LSP)."""
        report = self.generate_sprint_report(sprint_id)
        return exporter.export(report)

    def calculate_team_velocity(self) -> float:
        """Calculate average completed story points across all completed sprints."""
        completed_sprints = [
            sprint
            for sprint in self._sprint_reader.list_all()
            if sprint.status == SprintStatus.COMPLETED
        ]
        if not completed_sprints:
            return 0.0

        all_tasks = self._task_reader.list_all()
        total_delivered = 0
        for sprint in completed_sprints:
            total_delivered += sum(
                task.story_points
                for task in all_tasks
                if task.sprint_id == sprint.id and task.status == TaskStatus.DONE
            )
        return round(total_delivered / len(completed_sprints), 2)
