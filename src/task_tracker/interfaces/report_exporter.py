"""Abstract report exporter contract supporting extensible output formats (OCP/LSP)."""

from __future__ import annotations

from abc import ABC, abstractmethod

from task_tracker.domain.models import SprintReport


class ReportExporter(ABC):
    """Converts a SprintReport read model into a formatted string representation."""

    @property
    @abstractmethod
    def format_name(self) -> str:
        """Return the short canonical name of the export format (e.g. 'markdown')."""

    @abstractmethod
    def export(self, report: SprintReport) -> str:
        """Render the sprint report into a non-empty string without mutating the input."""
