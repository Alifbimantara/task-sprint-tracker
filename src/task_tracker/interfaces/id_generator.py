"""Identifier generation abstraction (DIP/ISP)."""

from __future__ import annotations

from typing import Protocol


class IdGenerator(Protocol):
    """Generates unique identifiers for domain entities."""

    def next_id(self, prefix: str) -> str:
        """Generate a new unique identifier with the given prefix."""
        ...
