"""Concrete Clock implementations for production and deterministic testing."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta


class SystemClock:
    """Production clock returning the current UTC time."""

    def now(self) -> datetime:
        """Return current UTC timestamp."""
        return datetime.now(UTC)


class FixedClock:
    """Deterministic clock for predictable unit and integration testing."""

    def __init__(self, initial_time: datetime) -> None:
        self._current = (
            initial_time if initial_time.tzinfo is not None else initial_time.replace(tzinfo=UTC)
        )

    def now(self) -> datetime:
        """Return the configured timestamp."""
        return self._current

    def advance(self, delta: timedelta) -> datetime:
        """Advance the clock by the given duration and return the new time."""
        self._current = self._current + delta
        return self._current
