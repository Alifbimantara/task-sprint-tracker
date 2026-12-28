"""Shared pytest fixtures providing deterministic test doubles and wired services (DIP)."""

from __future__ import annotations

from datetime import UTC, datetime

import pytest

from task_tracker.infrastructure.clock import FixedClock
from task_tracker.infrastructure.id_generator import SequentialIdGenerator
from task_tracker.infrastructure.memory_repositories import (
    InMemorySprintRepository,
    InMemoryTaskRepository,
)
from task_tracker.infrastructure.notifiers import InMemoryNotifier
from task_tracker.services.report_service import ReportService
from task_tracker.services.sprint_service import SprintService
from task_tracker.services.task_service import TaskService


@pytest.fixture
def fixed_clock() -> FixedClock:
    """Provide a deterministic UTC clock anchored at 2026-12-01T09:00:00Z."""
    return FixedClock(datetime(2026, 12, 1, 9, 0, 0, tzinfo=UTC))


@pytest.fixture
def id_generator() -> SequentialIdGenerator:
    """Provide a fresh sequential ID generator."""
    return SequentialIdGenerator()


@pytest.fixture
def task_repo() -> InMemoryTaskRepository:
    """Provide an isolated in-memory task repository."""
    return InMemoryTaskRepository()


@pytest.fixture
def sprint_repo() -> InMemorySprintRepository:
    """Provide an isolated in-memory sprint repository."""
    return InMemorySprintRepository()


@pytest.fixture
def spy_notifier() -> InMemoryNotifier:
    """Provide an in-memory spy notifier to assert emitted events."""
    return InMemoryNotifier()


@pytest.fixture
def task_service(
    task_repo: InMemoryTaskRepository,
    id_generator: SequentialIdGenerator,
    fixed_clock: FixedClock,
    spy_notifier: InMemoryNotifier,
) -> TaskService:
    """Provide a TaskService wired with deterministic in-memory doubles."""
    return TaskService(
        task_repo=task_repo,
        id_generator=id_generator,
        clock=fixed_clock,
        notifier=spy_notifier,
    )


@pytest.fixture
def sprint_service(
    sprint_repo: InMemorySprintRepository,
    task_repo: InMemoryTaskRepository,
    id_generator: SequentialIdGenerator,
    fixed_clock: FixedClock,
    spy_notifier: InMemoryNotifier,
) -> SprintService:
    """Provide a SprintService wired with deterministic in-memory doubles."""
    return SprintService(
        sprint_repo=sprint_repo,
        task_repo=task_repo,
        id_generator=id_generator,
        clock=fixed_clock,
        notifier=spy_notifier,
    )


@pytest.fixture
def report_service(
    sprint_repo: InMemorySprintRepository,
    task_repo: InMemoryTaskRepository,
    fixed_clock: FixedClock,
) -> ReportService:
    """Provide a ReportService wired with read-only repository references (ISP)."""
    return ReportService(
        sprint_reader=sprint_repo,
        task_reader=task_repo,
        clock=fixed_clock,
    )
