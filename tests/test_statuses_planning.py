import asyncio
import unittest
from pathlib import Path
from typing import Any

import pytest
from mcp_types import CallToolResult

from chitty.mcp import create_server
from tests.conftest import CliRepo

REPO = Path(__file__).resolve().parents[1]


def call(name: str, **arguments: Any) -> Any:
    result = asyncio.run(create_server(Path.cwd()).call_tool(name, arguments))
    assert isinstance(result, CallToolResult)
    content = result.structured_content
    assert content is not None
    return content.get("result", content)


class PlanningStatusesRepo(CliRepo):
    def add_planning_and_cold_read(self):
        self.run("add", "Plan me", "-s", "planning", "-d", "x")
        self.run("add", "Read me", "-d", "x")
        self.run("edit", "TASK-2", "-s", "cold-read")


@pytest.fixture
def planning_statuses(cli: CliRepo) -> PlanningStatusesRepo:
    case = PlanningStatusesRepo(cli.tmp, cli.root, cli.config_home)
    return case


def test_to_plan_is_listed_but_not_selected_next(planning_statuses: PlanningStatusesRepo):
    """`to-plan` tickets are listed but `chitty next` skips them, since they are not ready."""
    planning_statuses.run("add", "Awaiting planning", "-s", "to-plan", "-d", "x")
    planning_statuses.run("add", "Ready", "-s", "todo", "-d", "x", "--ac", "Works")
    assert "📥 plan" in planning_statuses.run("list").stdout
    assert sorted(task["id"] for task in call("list")) == ["TASK-1", "TASK-2"]
    assert "TASK-2" in planning_statuses.run("next").stdout


def test_cli_add_and_edit_accept_both_statuses(planning_statuses: PlanningStatusesRepo):
    """`chitty add` and `edit` accept `planning` and `cold-read`."""
    planning_statuses.run("add", "Plan me", "-s", "planning", "-d", "x")
    assert planning_statuses.json("show", "TASK-1")["status"] == "planning"
    planning_statuses.run("edit", "TASK-1", "-s", "cold-read")
    assert planning_statuses.json("show", "TASK-1")["status"] == "cold-read"


def test_mcp_edit_accepts_both_statuses(planning_statuses: PlanningStatusesRepo):
    """The MCP `edit` tool accepts `planning` and `cold-read`, matching the CLI."""
    planning_statuses.run("add", "Plan me", "-d", "x")
    call("edit", id="TASK-1", status="planning")
    assert planning_statuses.json("show", "TASK-1")["status"] == "planning"
    call("edit", id="TASK-1", status="cold-read")
    assert planning_statuses.json("show", "TASK-1")["status"] == "cold-read"


def test_list_without_status_shows_planning_and_cold_read(planning_statuses: PlanningStatusesRepo):
    """`chitty list` shows planning and cold-read tickets by default but hides backlog and done."""
    planning_statuses.add_planning_and_cold_read()
    planning_statuses.run("add", "Idea", "-c", "tasks", "-s", "backlog")
    planning_statuses.run("add", "Finished", "-c", "tasks", "-d", "x")
    planning_statuses.run("edit", "TASK-4", "-s", "review")
    planning_statuses.run(
        "edit",
        "TASK-4",
        "-s",
        "done",
        "--note",
        "Reviewed: complete",
        "--override-review-independence",
    )
    output = planning_statuses.run("list").stdout
    assert "📝 plnng" in output
    assert "🔎 cold" in output
    assert "bklog" not in output
    assert "done" not in output


def test_mcp_list_without_status_returns_planning_and_cold_read(
    planning_statuses: PlanningStatusesRepo,
):
    """MCP `list` defaults to the same open tickets as the CLI, planning and cold-read included."""
    planning_statuses.add_planning_and_cold_read()
    planning_statuses.run("add", "Idea", "-s", "backlog")
    planning_statuses.run("add", "Finished", "-d", "x")
    planning_statuses.run("edit", "TASK-4", "-s", "review")
    planning_statuses.run(
        "edit",
        "TASK-4",
        "-s",
        "done",
        "--note",
        "Reviewed: complete",
        "--override-review-independence",
    )
    ids = sorted(task["id"] for task in call("list"))
    assert ids == ["TASK-1", "TASK-2"]


def test_next_never_picks_planning_or_cold_read(planning_statuses: PlanningStatusesRepo):
    """`chitty next` never picks a ticket still being planned or cold-read."""
    planning_statuses.add_planning_and_cold_read()
    result = planning_statuses.run("next", exit_code=3)
    assert "no next ticket" in result.stderr


def test_docs_list_both_statuses(
    planning_statuses: PlanningStatusesRepo, subtests: pytest.Subtests
):
    """The CLI docs and README show the list labels for the planning statuses."""
    for name in ("docs/plan/cli.md", "README.md"):
        text = (REPO / name).read_text()
        with subtests.test(document=name):
            assert "📥 plan" in text
            assert "📝 plnng" in text
            assert "🔎 cold" in text


if __name__ == "__main__":
    unittest.main()
