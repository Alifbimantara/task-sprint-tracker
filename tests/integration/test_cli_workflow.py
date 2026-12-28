"""End-to-end integration tests exercising the CLI and atomic JSON persistence."""

from __future__ import annotations

import io
import json
from datetime import UTC, datetime
from pathlib import Path

import pytest

from task_tracker.cli.main import main
from task_tracker.infrastructure.clock import FixedClock


def _run_cli(
    args: list[str],
    *,
    clock: FixedClock,
) -> tuple[int, str, str]:
    stdout = io.StringIO()
    stderr = io.StringIO()
    code = main(args, stdout=stdout, stderr=stderr, clock=clock)
    return code, stdout.getvalue(), stderr.getvalue()


@pytest.mark.integration
class TestCliEndToEndWorkflow:
    def test_full_sprint_lifecycle_via_cli(self, tmp_path: Path) -> None:
        db = str(tmp_path / "tracker.json")
        clock = FixedClock(datetime(2026, 12, 10, 9, 0, tzinfo=UTC))

        # Empty listings initially
        code, out, _ = _run_cli(["--db", db, "task", "list"], clock=clock)
        assert code == 0 and "No tasks found." in out

        code, out, _ = _run_cli(["--db", db, "sprint", "list"], clock=clock)
        assert code == 0 and "No sprints found." in out

        # Create tasks with verbose event output
        code, out, err = _run_cli(
            [
                "--db",
                db,
                "--verbose",
                "task",
                "add",
                "Design SOLID interfaces",
                "--priority",
                "high",
                "--points",
                "5",
                "--assignee",
                "Alif",
            ],
            clock=clock,
        )
        assert code == 0
        assert "Created TASK-001" in out
        assert "task.created" in err

        code, out, _ = _run_cli(
            [
                "--db",
                db,
                "task",
                "add",
                "Fix overdue bug",
                "--priority",
                "critical",
                "--points",
                "3",
                "--due",
                "2026-12-08",
            ],
            clock=clock,
        )
        assert code == 0 and "Created TASK-002" in out

        # Assign and filter tasks
        code, out, _ = _run_cli(["--db", db, "task", "assign", "TASK-002", "Alif"], clock=clock)
        assert code == 0 and "Assigned TASK-002 to Alif" in out

        code, out, _ = _run_cli(
            [
                "--db",
                db,
                "task",
                "list",
                "--assignee",
                "alif",
                "--priority",
                "critical",
                "--status",
                "todo",
                "--sprint",
                "backlog",
                "--overdue",
            ],
            clock=clock,
        )
        assert code == 0
        assert "TASK-002" in out
        assert "TASK-001" not in out

        # Create sprint, attach tasks, enforce capacity, and start
        code, out, _ = _run_cli(
            ["--db", db, "sprint", "create", "Sprint 1", "--capacity", "8", "--goal", "MVP"],
            clock=clock,
        )
        assert code == 0 and "Created SPRINT-001" in out

        assert (
            _run_cli(["--db", db, "sprint", "add-task", "SPRINT-001", "TASK-001"], clock=clock)[0]
            == 0
        )
        assert (
            _run_cli(["--db", db, "sprint", "add-task", "SPRINT-001", "TASK-002"], clock=clock)[0]
            == 0
        )

        code, out, _ = _run_cli(["--db", db, "sprint", "list"], clock=clock)
        assert code == 0 and "8/ 8 pts" in out

        assert _run_cli(["--db", db, "sprint", "start", "SPRINT-001"], clock=clock)[0] == 0

        # Invalid transition fails cleanly with exit code 1
        code, _, err = _run_cli(["--db", db, "task", "move", "TASK-001", "done"], clock=clock)
        assert code == 1
        assert "Error: Invalid task transition" in err

        # Complete TASK-001 through valid workflow
        assert (
            _run_cli(["--db", db, "task", "move", "TASK-001", "in_progress"], clock=clock)[0] == 0
        )
        assert _run_cli(["--db", db, "task", "move", "TASK-001", "in_review"], clock=clock)[0] == 0
        assert _run_cli(["--db", db, "task", "move", "TASK-001", "done"], clock=clock)[0] == 0

        # Export reports in Markdown, JSON, and CSV
        code, md_out, _ = _run_cli(
            ["--db", db, "sprint", "report", "SPRINT-001", "--format", "markdown"],
            clock=clock,
        )
        assert code == 0 and "62.5%" in md_out

        code, json_out, _ = _run_cli(
            ["--db", db, "sprint", "report", "SPRINT-001", "--format", "json"],
            clock=clock,
        )
        assert code == 0
        parsed = json.loads(json_out)
        assert parsed["completed_points"] == 5
        assert parsed["overdue_task_ids"] == ["TASK-002"]

        code, csv_out, _ = _run_cli(
            ["--db", db, "sprint", "report", "SPRINT-001", "--format", "csv"],
            clock=clock,
        )
        assert code == 0 and "completion_rate,62.5" in csv_out

        # Complete sprint (TASK-002 carried over) & check velocity
        code, out, _ = _run_cli(["--db", db, "sprint", "complete", "SPRINT-001"], clock=clock)
        assert code == 0 and "carried over 1 task(s)" in out

        code, out, _ = _run_cli(["--db", db, "velocity"], clock=clock)
        assert code == 0 and "5.00 points/sprint" in out

        # Remove & delete path + invalid due date error handling
        code, _, err = _run_cli(
            ["--db", db, "task", "add", "Bad date", "--due", "not-a-date"],
            clock=clock,
        )
        assert code == 1 and "Invalid --due format" in err

        code, out, _ = _run_cli(["--db", db, "task", "delete", "TASK-002"], clock=clock)
        assert code == 0 and "Deleted TASK-002" in out

    def test_sprint_remove_task_cli_command(self, tmp_path: Path) -> None:
        db = str(tmp_path / "remove.json")
        clock = FixedClock(datetime(2026, 12, 10, 9, 0, tzinfo=UTC))

        _run_cli(["--db", db, "task", "add", "Removable", "--points", "3"], clock=clock)
        _run_cli(["--db", db, "sprint", "create", "Sprint X", "--capacity", "10"], clock=clock)
        _run_cli(["--db", db, "sprint", "add-task", "SPRINT-001", "TASK-001"], clock=clock)

        code, out, _ = _run_cli(
            ["--db", db, "sprint", "remove-task", "SPRINT-001", "TASK-001"],
            clock=clock,
        )
        assert code == 0 and "Removed TASK-001 from SPRINT-001" in out
