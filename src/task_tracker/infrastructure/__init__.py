"""Concrete infrastructure adapters implementing domain interfaces."""

from task_tracker.infrastructure.clock import FixedClock, SystemClock
from task_tracker.infrastructure.id_generator import SequentialIdGenerator, UuidIdGenerator
from task_tracker.infrastructure.json_repositories import (
    JsonFileSprintRepository,
    JsonFileTaskRepository,
)
from task_tracker.infrastructure.memory_repositories import (
    InMemorySprintRepository,
    InMemoryTaskRepository,
)
from task_tracker.infrastructure.notifiers import (
    CompositeNotifier,
    ConsoleNotifier,
    InMemoryNotifier,
    NullNotifier,
)

__all__ = [
    "CompositeNotifier",
    "ConsoleNotifier",
    "FixedClock",
    "InMemoryNotifier",
    "InMemorySprintRepository",
    "InMemoryTaskRepository",
    "JsonFileSprintRepository",
    "JsonFileTaskRepository",
    "NullNotifier",
    "SequentialIdGenerator",
    "SystemClock",
    "UuidIdGenerator",
]
