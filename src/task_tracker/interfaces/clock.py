"""Clock abstraction enabling deterministic time-based testing (DIP/ISP)."""

from __future__ import annotations

from datetime import datetime
from typing import Protocol


class Clock(Protocol):
    """Provides the current UTC timestamp."""

    def now(self) -> datetime:
        """Return the current timezone-aware datetime."""
        ...
