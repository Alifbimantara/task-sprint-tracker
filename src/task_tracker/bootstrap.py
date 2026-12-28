"""Composition Root wiring concrete adapters into SOLID services (DIP)."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from task_tracker.exporters.csv_exporter import CsvReportExporter
from task_tracker.exporters.json_exporter import JsonReportExporter
from task_tracker.exporters.markdown_exporter import MarkdownReportExporter
from task_tracker.infrastructure.clock import SystemClock
from task_tracker.infrastructure.id_generator import SequentialIdGenerator
from task_tracker.infrastructure.json_repositories import (
    JsonFileSprintRepository,
    JsonFileTaskRepository,
)
from task_tracker.infrastructure.memory_repositories import (
    InMemorySprintRepository,
    InMemoryTaskRepository,
)
from task_tracker.infrastructure.notifiers import NullNotifier
from task_tracker.interfaces.clock import Clock
from task_tracker.interfaces.notifier import NotificationChannel
from task_tracker.interfaces.report_exporter import ReportExporter
from task_tracker.interfaces.repositories import SprintRepository, TaskRepository
from task_tracker.services.report_service import ReportService
from task_tracker.services.sprint_service import SprintService
from task_tracker.services.task_service import TaskService


@dataclass(frozen=True, slots=True)
class ApplicationContainer:
    """Bundled application services and registered report exporters."""

    task_service: TaskService
    sprint_service: SprintService
    report_service: ReportService
    exporters: dict[str, ReportExporter]


def build_application(
    *,
    db_path: str | Path | None = None,
    clock: Clock | None = None,
    notifier: NotificationChannel | None = None,
) -> ApplicationContainer:
    """Assemble concrete infrastructure and inject it into domain services."""
    active_clock: Clock = clock if clock is not None else SystemClock()
    active_notifier: NotificationChannel = notifier if notifier is not None else NullNotifier()

    task_repo: TaskRepository
    sprint_repo: SprintRepository

    if db_path is not None:
        task_repo = JsonFileTaskRepository(db_path)
        sprint_repo = JsonFileSprintRepository(db_path)
        existing_ids = [t.id for t in task_repo.list_all()] + [s.id for s in sprint_repo.list_all()]
        id_generator = SequentialIdGenerator.from_existing_ids(existing_ids)
    else:
        task_repo = InMemoryTaskRepository()
        sprint_repo = InMemorySprintRepository()
        id_generator = SequentialIdGenerator()

    task_service = TaskService(
        task_repo=task_repo,
        id_generator=id_generator,
        clock=active_clock,
        notifier=active_notifier,
    )
    sprint_service = SprintService(
        sprint_repo=sprint_repo,
        task_repo=task_repo,
        id_generator=id_generator,
        clock=active_clock,
        notifier=active_notifier,
    )
    report_service = ReportService(
        sprint_reader=sprint_repo,
        task_reader=task_repo,
        clock=active_clock,
    )

    registered_exporters: list[ReportExporter] = [
        MarkdownReportExporter(),
        JsonReportExporter(),
        CsvReportExporter(),
    ]
    exporters = {exporter.format_name: exporter for exporter in registered_exporters}

    return ApplicationContainer(
        task_service=task_service,
        sprint_service=sprint_service,
        report_service=report_service,
        exporters=exporters,
    )
