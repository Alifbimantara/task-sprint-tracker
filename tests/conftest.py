"""Shared pytest fixtures providing deterministic test doubles (DIP)."""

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
