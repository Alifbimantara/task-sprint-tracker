"""Immutable domain events emitted by application services."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any


@dataclass(frozen=True, slots=True)
class DomainEvent:
    """Represents a significant domain occurrence for notification subscribers."""

    name: str
    occurred_at: datetime
    payload: dict[str, Any] = field(default_factory=dict)
