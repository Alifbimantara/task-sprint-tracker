"""Notification channel abstraction (DIP/OCP)."""

from __future__ import annotations

from typing import Protocol

from task_tracker.domain.events import DomainEvent


class NotificationChannel(Protocol):
    """Publishes domain events to an external or in-memory destination."""

    def notify(self, event: DomainEvent) -> None:
        """Deliver a domain event notification."""
        ...
