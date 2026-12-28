"""Notification channel implementations adhering to LSP and OCP."""

from __future__ import annotations

import sys
from collections.abc import Sequence
from typing import TextIO

from task_tracker.domain.events import DomainEvent
from task_tracker.interfaces.notifier import NotificationChannel


class NullNotifier:
    """No-op notifier useful when notifications are intentionally disabled."""

    def notify(self, event: DomainEvent) -> None:
        """Discard the domain event silently."""


class InMemoryNotifier:
    """Records emitted domain events in memory (ideal for auditing and tests)."""

    def __init__(self) -> None:
        self.events: list[DomainEvent] = []

    def notify(self, event: DomainEvent) -> None:
        """Append the event to the internal log."""
        self.events.append(event)


class ConsoleNotifier:
    """Writes human-readable domain event logs to a text stream."""

    def __init__(self, stream: TextIO | None = None) -> None:
        self._stream = stream

    def notify(self, event: DomainEvent) -> None:
        """Write formatted event summary to the configured output stream."""
        target = self._stream if self._stream is not None else sys.stdout
        details = ", ".join(f"{key}={value}" for key, value in event.payload.items())
        line = f"[{event.occurred_at.isoformat()}] {event.name}"
        if details:
            line = f"{line} ({details})"
        target.write(f"{line}\n")


class CompositeNotifier:
    """Broadcasts each domain event to multiple notification channels."""

    def __init__(self, channels: Sequence[NotificationChannel]) -> None:
        self._channels = tuple(channels)

    def notify(self, event: DomainEvent) -> None:
        """Deliver the event sequentially to every registered channel."""
        for channel in self._channels:
            channel.notify(event)
