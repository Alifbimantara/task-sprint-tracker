"""JSON report exporter implementation."""

from __future__ import annotations

import json

from task_tracker.domain.models import SprintReport
from task_tracker.interfaces.report_exporter import ReportExporter


class JsonReportExporter(ReportExporter):
    """Formats a SprintReport as an indented JSON string."""

    @property
    def format_name(self) -> str:
        return "json"

    def export(self, report: SprintReport) -> str:
        payload = {
            "sprint_id": report.sprint_id,
            "sprint_name": report.sprint_name,
            "sprint_status": report.sprint_status.value,
            "capacity_points": report.capacity_points,
            "total_tasks": report.total_tasks,
            "total_points": report.total_points,
            "completed_tasks": report.completed_tasks,
            "completed_points": report.completed_points,
            "completion_rate": report.completion_rate,
            "status_breakdown": dict(report.status_breakdown),
            "overdue_task_ids": list(report.overdue_task_ids),
            "generated_at": report.generated_at.isoformat(),
        }
        return json.dumps(payload, indent=2, ensure_ascii=False)
