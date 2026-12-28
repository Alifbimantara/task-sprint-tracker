"""Segregated abstract contracts supporting ISP, OCP, LSP, and DIP."""

from task_tracker.interfaces.clock import Clock
from task_tracker.interfaces.filter_strategy import TaskFilter
from task_tracker.interfaces.id_generator import IdGenerator
from task_tracker.interfaces.notifier import NotificationChannel
from task_tracker.interfaces.report_exporter import ReportExporter
from task_tracker.interfaces.repositories import (
    SprintReader,
    SprintRepository,
    SprintWriter,
    TaskReader,
    TaskRepository,
    TaskWriter,
)

__all__ = [
    "Clock",
    "IdGenerator",
    "NotificationChannel",
    "ReportExporter",
    "SprintReader",
    "SprintRepository",
    "SprintWriter",
    "TaskFilter",
    "TaskReader",
    "TaskRepository",
    "TaskWriter",
]
