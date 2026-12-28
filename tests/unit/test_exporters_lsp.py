"""LSP contract tests verifying all ReportExporter implementations are interchangeable."""

from __future__ import annotations

import csv
import io
import json
from datetime import UTC, datetime

import pytest

from task_tracker.domain.enums import SprintStatus
from task_tracker.domain.models import SprintReport
from task_tracker.exporters.csv_exporter import CsvReportExporter
from task_tracker.exporters.json_exporter import JsonReportExporter
from task_tracker.exporters.markdown_exporter import MarkdownReportExporter
from task_tracker.interfaces.report_exporter import ReportExporter


def _sample_report(*, overdue: tuple[str, ...] = ("TASK-003",)) -> SprintReport:
    return SprintReport(
        sprint_id="SPRINT-001",
        sprint_name="Sprint Release",
        sprint_status=SprintStatus.ACTIVE,
        capacity_points=20,
        total_tasks=4,
        total_points=16,
        completed_tasks=3,
        completed_points=12,
        completion_rate=75.0,
        status_breakdown={
            "todo": 0,
            "in_progress": 1,
            "blocked": 0,
            "in_review": 0,
            "done": 3,
        },
        overdue_task_ids=overdue,
        generated_at=datetime(2026, 12, 10, 10, 30, tzinfo=UTC),
    )


@pytest.mark.unit
@pytest.mark.parametrize(
    "exporter",
    [MarkdownReportExporter(), JsonReportExporter(), CsvReportExporter()],
    ids=lambda exp: exp.format_name,
)
def test_exporters_obey_lsp_contract(exporter: ReportExporter) -> None:
    report = _sample_report()
    output = exporter.export(report)

    assert isinstance(exporter.format_name, str) and exporter.format_name.strip()
    assert isinstance(output, str) and output.strip()
    assert "SPRINT-001" in output
    assert "Sprint Release" in output
    assert "75.0" in output
    assert "TASK-003" in output


@pytest.mark.unit
def test_exporter_specific_formats_are_syntactically_valid() -> None:
    report = _sample_report(overdue=())

    # JSON format parses cleanly
    json_data = json.loads(JsonReportExporter().export(report))
    assert json_data["completion_rate"] == 75.0
    assert json_data["overdue_task_ids"] == []

    # CSV format parses into expected metric-value rows
    csv_text = CsvReportExporter().export(report)
    rows = dict(csv.reader(io.StringIO(csv_text)))
    assert rows["sprint_id"] == "SPRINT-001"
    assert rows["completion_rate"] == "75.0"
    assert rows["status_done"] == "3"

    # Markdown format renders clean empty overdue section
    md_text = MarkdownReportExporter().export(report)
    assert "# Sprint Report: Sprint Release (SPRINT-001)" in md_text
    assert "- None" in md_text
