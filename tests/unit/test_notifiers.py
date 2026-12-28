"""Unit tests for infrastructure clocks, ID generators, and notification channels."""

from __future__ import annotations

import io
from datetime import UTC, datetime, timedelta

import pytest

from task_tracker.domain.events import DomainEvent
from task_tracker.domain.exceptions import ValidationError
from task_tracker.infrastructure.clock import FixedClock, SystemClock
from task_tracker.infrastructure.id_generator import SequentialIdGenerator, UuidIdGenerator
from task_tracker.infrastructure.notifiers import (
    CompositeNotifier,
    ConsoleNotifier,
    InMemoryNotifier,
    NullNotifier,
)


@pytest.mark.unit
def test_clocks_return_timezone_aware_utc() -> None:
    system_now = SystemClock().now()
    assert system_now.tzinfo is not None

    base = datetime(2026, 12, 1, 9, 0)
    clock = FixedClock(base)
    assert clock.now().tzinfo == UTC
    advanced = clock.advance(timedelta(hours=2))
    assert advanced == datetime(2026, 12, 1, 11, 0, tzinfo=UTC)


@pytest.mark.unit
def test_id_generators_produce_valid_ids_and_resume_counters() -> None:
    seq = SequentialIdGenerator.from_existing_ids(["TASK-002", "TASK-010", "SPRINT-001", "NOHYPH"])
    assert seq.next_id("task") == "TASK-011"
    assert seq.next_id("sprint") == "SPRINT-002"

    uuid_gen = UuidIdGenerator()
    first = uuid_gen.next_id("task")
    second = uuid_gen.next_id("task")
    assert first.startswith("TASK-")
    assert first != second

    with pytest.raises(ValidationError):
        seq.next_id("   ")
    with pytest.raises(ValidationError):
        uuid_gen.next_id("")


@pytest.mark.unit
def test_notifiers_obey_lsp_and_broadcast_via_composite() -> None:
    event = DomainEvent(
        name="task.created",
        occurred_at=datetime(2026, 12, 1, 9, 0, tzinfo=UTC),
        payload={"task_id": "TASK-001", "title": "Init"},
    )
    buffer = io.StringIO()
    mem = InMemoryNotifier()
    console = ConsoleNotifier(stream=buffer)
    null = NullNotifier()

    composite = CompositeNotifier([mem, console, null])
    composite.notify(event)

    assert mem.events == [event]
    output = buffer.getvalue()
    assert "task.created" in output
    assert "task_id=TASK-001" in output
