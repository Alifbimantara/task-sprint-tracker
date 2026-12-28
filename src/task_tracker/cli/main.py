"""Thin CLI adapter delegating all business logic to application services (SRP)."""

from __future__ import annotations

import argparse
import sys
from collections.abc import Sequence
from datetime import UTC, datetime
from typing import TextIO

from task_tracker.bootstrap import build_application
from task_tracker.domain.enums import TaskPriority, TaskStatus
from task_tracker.domain.exceptions import DomainError, ValidationError
from task_tracker.infrastructure.notifiers import ConsoleNotifier, NullNotifier
from task_tracker.interfaces.clock import Clock
from task_tracker.interfaces.filter_strategy import TaskFilter
from task_tracker.strategies.task_filters import (
    AndFilter,
    AssigneeFilter,
    OverdueFilter,
    PriorityFilter,
    SprintFilter,
    StatusFilter,
)


def _parse_due_date(raw: str | None) -> datetime | None:
    if raw is None:
        return None
    try:
        parsed = datetime.fromisoformat(raw)
    except ValueError as exc:
        raise ValidationError(
            f"Invalid --due format '{raw}'. Use ISO-8601 (e.g. 2026-12-31)."
        ) from exc
    if parsed.tzinfo is None:
        return parsed.replace(tzinfo=UTC)
    return parsed


def build_parser() -> argparse.ArgumentParser:
    """Construct the CLI argument parser."""
    parser = argparse.ArgumentParser(
        prog="task-tracker",
        description="Task & Sprint Tracker CLI (SOLID Architecture Capstone)",
    )
    parser.add_argument(
        "--db",
        default=".task-tracker/data.json",
        help="Path to JSON storage file (default: .task-tracker/data.json).",
    )
    parser.add_argument(
        "--verbose",
        action="store_true",
        help="Print emitted domain events to stderr.",
    )

    subparsers = parser.add_subparsers(dest="resource", required=True)

    # --- task commands ---
    task_parser = subparsers.add_parser("task", help="Manage tasks")
    task_sub = task_parser.add_subparsers(dest="action", required=True)

    task_add = task_sub.add_parser("add", help="Create a new task")
    task_add.add_argument("title", help="Task title")
    task_add.add_argument("--desc", default="", help="Optional task description")
    task_add.add_argument(
        "--priority",
        choices=[p.value for p in TaskPriority],
        default=TaskPriority.MEDIUM.value,
    )
    task_add.add_argument("--points", type=int, default=1, help="Story points (1-21)")
    task_add.add_argument("--assignee", default=None, help="Assignee name")
    task_add.add_argument("--due", default=None, help="Due date in ISO-8601 (YYYY-MM-DD)")

    task_list = task_sub.add_parser("list", help="List or filter tasks")
    task_list.add_argument("--status", choices=[s.value for s in TaskStatus], default=None)
    task_list.add_argument("--priority", choices=[p.value for p in TaskPriority], default=None)
    task_list.add_argument("--assignee", default=None)
    task_list.add_argument("--sprint", default=None, help="Sprint ID or 'backlog'")
    task_list.add_argument("--overdue", action="store_true", help="Only overdue tasks")

    task_assign = task_sub.add_parser("assign", help="Assign a task to a team member")
    task_assign.add_argument("task_id", help="Task ID")
    task_assign.add_argument("assignee", help="Assignee name")

    task_move = task_sub.add_parser("move", help="Transition task status")
    task_move.add_argument("task_id", help="Task ID")
    task_move.add_argument("status", choices=[s.value for s in TaskStatus])

    task_delete = task_sub.add_parser("delete", help="Delete a task")
    task_delete.add_argument("task_id", help="Task ID")

    # --- sprint commands ---
    sprint_parser = subparsers.add_parser("sprint", help="Manage sprints")
    sprint_sub = sprint_parser.add_subparsers(dest="action", required=True)

    sprint_create = sprint_sub.add_parser("create", help="Create a new sprint")
    sprint_create.add_argument("name", help="Sprint name")
    sprint_create.add_argument("--capacity", type=int, required=True, help="Max story points")
    sprint_create.add_argument("--goal", default="", help="Sprint goal")

    sprint_sub.add_parser("list", help="List all sprints")

    sprint_add_task = sprint_sub.add_parser("add-task", help="Add a task to a sprint")
    sprint_add_task.add_argument("sprint_id")
    sprint_add_task.add_argument("task_id")

    sprint_rm_task = sprint_sub.add_parser("remove-task", help="Remove a task from a sprint")
    sprint_rm_task.add_argument("sprint_id")
    sprint_rm_task.add_argument("task_id")

    sprint_start = sprint_sub.add_parser("start", help="Start a planned sprint")
    sprint_start.add_argument("sprint_id")

    sprint_complete = sprint_sub.add_parser("complete", help="Complete an active sprint")
    sprint_complete.add_argument("sprint_id")

    sprint_report = sprint_sub.add_parser("report", help="Export a sprint progress report")
    sprint_report.add_argument("sprint_id")
    sprint_report.add_argument(
        "--format",
        choices=["markdown", "json", "csv"],
        default="markdown",
    )

    # --- velocity command ---
    subparsers.add_parser("velocity", help="Calculate average team velocity")

    return parser


def main(
    argv: Sequence[str] | None = None,
    *,
    stdout: TextIO | None = None,
    stderr: TextIO | None = None,
    clock: Clock | None = None,
) -> int:
    """Run the CLI application and return a POSIX exit status code."""
    out = stdout if stdout is not None else sys.stdout
    err = stderr if stderr is not None else sys.stderr
    parser = build_parser()
    args = parser.parse_args(list(argv) if argv is not None else None)

    notifier = ConsoleNotifier(stream=err) if args.verbose else NullNotifier()
    app = build_application(db_path=args.db, clock=clock, notifier=notifier)

    try:
        if args.resource == "task":
            _handle_task_command(args, app, out, clock)
        elif args.resource == "sprint":
            _handle_sprint_command(args, app, out)
        elif args.resource == "velocity":
            velocity = app.report_service.calculate_team_velocity()
            out.write(f"Team Velocity: {velocity:.2f} points/sprint\n")
        return 0
    except DomainError as exc:
        err.write(f"Error: {exc}\n")
        return 1


def _handle_task_command(
    args: argparse.Namespace, app: object, out: TextIO, clock: Clock | None
) -> None:
    from task_tracker.bootstrap import ApplicationContainer

    assert isinstance(app, ApplicationContainer)

    if args.action == "add":
        task = app.task_service.create_task(
            args.title,
            description=args.desc,
            priority=TaskPriority(args.priority),
            story_points=args.points,
            assignee=args.assignee,
            due_date=_parse_due_date(args.due),
        )
        out.write(
            f"Created {task.id}: {task.title} [{task.priority.value}, {task.story_points} pts]\n"
        )
        return

    if args.action == "list":
        filters: list[TaskFilter] = []
        if args.status:
            filters.append(StatusFilter(TaskStatus(args.status)))
        if args.priority:
            filters.append(PriorityFilter(TaskPriority(args.priority)))
        if args.assignee:
            filters.append(AssigneeFilter(args.assignee))
        if args.sprint:
            sprint_id = None if args.sprint.lower() == "backlog" else args.sprint
            filters.append(SprintFilter(sprint_id))
        if args.overdue:
            now = clock.now() if clock is not None else datetime.now(UTC)
            filters.append(OverdueFilter(now))

        tasks = (
            app.task_service.filter_tasks(AndFilter(*filters))
            if filters
            else app.task_service.list_tasks()
        )
        if not tasks:
            out.write("No tasks found.\n")
            return
        for task in tasks:
            assignee = task.assignee or "unassigned"
            sprint_tag = task.sprint_id or "backlog"
            out.write(
                f"{task.id} | {task.status.value:11} | {task.priority.value:8} | "
                f"{task.story_points:2} pts | {assignee:12} | {sprint_tag:10} | {task.title}\n"
            )
        return

    if args.action == "assign":
        task = app.task_service.assign_task(args.task_id, args.assignee)
        out.write(f"Assigned {task.id} to {task.assignee}\n")
        return

    if args.action == "move":
        task = app.task_service.transition_task(args.task_id, TaskStatus(args.status))
        out.write(f"Moved {task.id} to {task.status.value}\n")
        return

    if args.action == "delete":
        app.task_service.delete_task(args.task_id)
        out.write(f"Deleted {args.task_id}\n")


def _handle_sprint_command(args: argparse.Namespace, app: object, out: TextIO) -> None:
    from task_tracker.bootstrap import ApplicationContainer

    assert isinstance(app, ApplicationContainer)

    if args.action == "create":
        sprint = app.sprint_service.create_sprint(
            args.name, capacity_points=args.capacity, goal=args.goal
        )
        out.write(f"Created {sprint.id}: {sprint.name} (capacity: {sprint.capacity_points} pts)\n")
        return

    if args.action == "list":
        sprints = app.sprint_service.list_sprints()
        if not sprints:
            out.write("No sprints found.\n")
            return
        for sprint in sprints:
            load = app.sprint_service.get_sprint_load(sprint.id)
            out.write(
                f"{sprint.id} | {sprint.status.value:9} | "
                f"{load:2}/{sprint.capacity_points:2} pts | {sprint.name}\n"
            )
        return

    if args.action == "add-task":
        app.sprint_service.add_task_to_sprint(args.sprint_id, args.task_id)
        out.write(f"Added {args.task_id} to {args.sprint_id}\n")
        return

    if args.action == "remove-task":
        app.sprint_service.remove_task_from_sprint(args.sprint_id, args.task_id)
        out.write(f"Removed {args.task_id} from {args.sprint_id}\n")
        return

    if args.action == "start":
        sprint = app.sprint_service.start_sprint(args.sprint_id)
        out.write(f"Started {sprint.id} ({sprint.name})\n")
        return

    if args.action == "complete":
        sprint, carryover = app.sprint_service.complete_sprint(args.sprint_id)
        out.write(
            f"Completed {sprint.id} ({sprint.name}); carried over {len(carryover)} task(s).\n"
        )
        return

    if args.action == "report":
        exporter = app.exporters[args.format]
        rendered = app.report_service.export_sprint_report(args.sprint_id, exporter)
        out.write(rendered)
