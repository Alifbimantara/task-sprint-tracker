"""Concrete IdGenerator implementations."""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Iterable
from uuid import uuid4

from task_tracker.domain.exceptions import ValidationError


class SequentialIdGenerator:
    """Generates readable sequential IDs such as TASK-001 and SPRINT-001."""

    def __init__(self, initial_counters: dict[str, int] | None = None) -> None:
        self._counters: dict[str, int] = defaultdict(int)
        if initial_counters:
            for prefix, count in initial_counters.items():
                self._counters[prefix.upper()] = max(0, count)

    @classmethod
    def from_existing_ids(cls, existing_ids: Iterable[str]) -> SequentialIdGenerator:
        """Initialize counters from existing prefixed IDs to avoid collisions."""
        counters: dict[str, int] = {}
        for entity_id in existing_ids:
            if "-" not in entity_id:
                continue
            prefix, suffix = entity_id.rsplit("-", 1)
            if suffix.isdigit():
                key = prefix.upper()
                counters[key] = max(counters.get(key, 0), int(suffix))
        return cls(counters)

    def next_id(self, prefix: str) -> str:
        """Return the next zero-padded sequential identifier for a prefix."""
        normalized = prefix.strip().upper()
        if not normalized:
            raise ValidationError("ID prefix must be a non-empty string.")
        self._counters[normalized] += 1
        return f"{normalized}-{self._counters[normalized]:03d}"


class UuidIdGenerator:
    """Generates collision-resistant short UUID identifiers."""

    def next_id(self, prefix: str) -> str:
        """Return a unique prefixed UUID identifier."""
        normalized = prefix.strip().upper()
        if not normalized:
            raise ValidationError("ID prefix must be a non-empty string.")
        return f"{normalized}-{uuid4().hex[:8].upper()}"
