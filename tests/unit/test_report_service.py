"""Unit tests for ReportService verifying US-07, ISP compliance, and team velocity."""

from __future__ import annotations

from datetime import timedelta
from pathlib import Path

import pytest

from task_tracker.bootstrap import build_application
from task_tracker.domain.enums import TaskStatus
from task_tracker.domain.exceptions import EntityNotFoundError
from task_tracker.exporters.markdown_exporter import MarkdownReportExporter
from task_tracker.infrastructure.clock import FixedClock
from task_tracker.services.report_service import ReportService
from task_tracker.services.sprint_service import SprintService
from task_tracker.services.task_service import TaskService


@pytest.mark.unit
class TestReportService:
    def test_generate_report_metrics_and_overdue_detection(
        self,
        task_service: TaskService,
        sprint_service: SprintService,
        report_service: ReportService,
        fixed_clock: FixedClock,
    ) -> None:
        sprint = sprint_service.create_sprint("Sprint Alpha", capacity_points=15)
        t1 = task_service.create_task("Done 1", story_points=5)
        t2 = task_service.create_task("Done 2", story_points=3)
        t3 = task_service.create_task(
            "Overdue WIP",
            story_points=2,
            due_date=fixed_clock.now() - timedelta(hours=3),
        )

        for task in (t1, t2, t3):
            sprint_service.add_task_to_sprint(sprint.id, task.id)
        sprint_service.start_sprint(sprint.id)

        for done_task in (t1, t2):
            task_service.transition_task(done_task.id, TaskStatus.IN_PROGRESS)
            task_service.transition_task(done_task.id, TaskStatus.IN_REVIEW)
            task_service.transition_task(done_task.id, TaskStatus.DONE)
        task_service.transition_task(t3.id, TaskStatus.IN_PROGRESS)

        report = report_service.generate_sprint_report(sprint.id)

        assert report.sprint_id == sprint.id
        assert report.total_tasks == 3
        assert report.total_points == 10
        assert report.completed_tasks == 2
        assert report.completed_points == 8
        assert report.completion_rate == 80.0
        assert report.status_breakdown["done"] == 2
        assert report.status_breakdown["in_progress"] == 1
        assert report.overdue_task_ids == (t3.id,)

        rendered = report_service.export_sprint_report(sprint.id, MarkdownReportExporter())
        assert "80.0%" in rendered
        assert t3.id in rendered

    def test_empty_sprint_report_and_missing_sprint_error(
        self,
        sprint_service: SprintService,
        report_service: ReportService,
    ) -> None:
        empty_sprint = sprint_service.create_sprint("Empty Sprint", capacity_points=10)
        report = report_service.generate_sprint_report(empty_sprint.id)
        assert report.completion_rate == 0.0
        assert report.total_tasks == 0

        with pytest.raises(EntityNotFoundError):
            report_service.generate_sprint_report("SPRINT-999")

    def test_calculate_team_velocity_across_completed_sprints(
        self,
        task_service: TaskService,
        sprint_service: SprintService,
        report_service: ReportService,
    ) -> None:
        assert report_service.calculate_team_velocity() == 0.0

        # Sprint 1: delivers 8 points
        s1 = sprint_service.create_sprint("Sprint 1", capacity_points=10)
        t1 = task_service.create_task("S1 Task", story_points=8)
        sprint_service.add_task_to_sprint(s1.id, t1.id)
        sprint_service.start_sprint(s1.id)
        task_service.transition_task(t1.id, TaskStatus.IN_PROGRESS)
        task_service.transition_task(t1.id, TaskStatus.IN_REVIEW)
        task_service.transition_task(t1.id, TaskStatus.DONE)
        sprint_service.complete_sprint(s1.id)

        # Sprint 2: delivers 12 points (with 3 carried over)
        s2 = sprint_service.create_sprint("Sprint 2", capacity_points=15)
        t2 = task_service.create_task("S2 Done", story_points=12)
        t3 = task_service.create_task("S2 Carryover", story_points=3)
        sprint_service.add_task_to_sprint(s2.id, t2.id)
        sprint_service.add_task_to_sprint(s2.id, t3.id)
        sprint_service.start_sprint(s2.id)
        task_service.transition_task(t2.id, TaskStatus.IN_PROGRESS)
        task_service.transition_task(t2.id, TaskStatus.IN_REVIEW)
        task_service.transition_task(t2.id, TaskStatus.DONE)
        sprint_service.complete_sprint(s2.id)

        assert report_service.calculate_team_velocity() == 10.0

    def test_bootstrap_wires_in_memory_and_json_containers(
        self, tmp_path: Path, fixed_clock: FixedClock
    ) -> None:
        mem_app = build_application(clock=fixed_clock)
        assert set(mem_app.exporters.keys()) == {"markdown", "json", "csv"}
        created = mem_app.task_service.create_task("Memory task")
        assert created.id == "TASK-001"

        db_file = tmp_path / "tracker.json"
        json_app_1 = build_application(db_path=db_file, clock=fixed_clock)
        t1 = json_app_1.task_service.create_task("Persisted 1")
        assert t1.id == "TASK-001"

        # New container resumes sequential numbering from existing JSON file
        json_app_2 = build_application(db_path=db_file, clock=fixed_clock)
        t2 = json_app_2.task_service.create_task("Persisted 2")
        assert t2.id == "TASK-002"
