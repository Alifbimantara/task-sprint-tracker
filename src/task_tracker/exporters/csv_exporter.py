"""CSV report exporter implementation."""

from __future__ import annotations

import csv
import io

from task_tracker.domain.models import SprintReport
from task_tracker.interfaces.report_exporter import ReportExporter


class CsvReportExporter(ReportExporter):
    """Formats a SprintReport as a two-column key/value CSV document."""

    @property
    def format_name(self) -> str:
        return "csv"

    def export(self, report: SprintReport) -> str:
        buffer = io.StringIO()
        writer = csv.writer(buffer, lineterminator="\n")
        writer.writerow(["metric", "value"])
        writer.writerow(["sprint_id", report.sprint_id])
        writer.writerow(["sprint_name", report.sprint_name])
        writer.writerow(["sprint_status", report.sprint_status.value])
        writer.writerow(["capacity_points", report.capacity_points])
        writer.writerow(["total_tasks", report.total_tasks])
        writer.writerow(["total_points", report.total_points])
        writer.writerow(["completed_tasks", report.completed_tasks])
        writer.writerow(["completed_points", report.completed_points])
        writer.writerow(["completion_rate", f"{report.completion_rate:.1f}"])
        writer.writerow(["overdue_task_ids", ";".join(report.overdue_task_ids)])
        for status, count in report.status_breakdown.items():
            writer.writerow([f"status_{status}", count])
        writer.writerow(["generated_at", report.generated_at.isoformat()])
        return buffer.getvalue()
