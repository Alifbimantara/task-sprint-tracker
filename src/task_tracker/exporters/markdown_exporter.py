"""Markdown report exporter implementation."""

from __future__ import annotations

from task_tracker.domain.models import SprintReport
from task_tracker.interfaces.report_exporter import ReportExporter


class MarkdownReportExporter(ReportExporter):
    """Formats a SprintReport as a readable Markdown document."""

    @property
    def format_name(self) -> str:
        return "markdown"

    def export(self, report: SprintReport) -> str:
        lines = [
            f"# Sprint Report: {report.sprint_name} ({report.sprint_id})",
            "",
            f"- **Status:** `{report.sprint_status.value}`",
            f"- **Generated At:** `{report.generated_at.isoformat()}`",
            f"- **Capacity:** {report.total_points} / {report.capacity_points} story points",
            (
                f"- **Completion:** {report.completed_points} / {report.total_points} points "
                f"({report.completion_rate:.1f}%)"
            ),
            f"- **Tasks Completed:** {report.completed_tasks} / {report.total_tasks}",
            "",
            "## Status Breakdown",
            "",
            "| Status | Task Count |",
            "| :--- | ---: |",
        ]
        for status, count in report.status_breakdown.items():
            lines.append(f"| `{status}` | {count} |")

        lines.extend(["", "## Overdue Tasks", ""])
        if report.overdue_task_ids:
            for task_id in report.overdue_task_ids:
                lines.append(f"- `{task_id}`")
        else:
            lines.append("- None")

        return "\n".join(lines) + "\n"
