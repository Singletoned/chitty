"""Workflow-specific CLI and MCP command availability."""

import asyncio
import re
from pathlib import Path
from typing import cast

import pytest
from click.testing import CliRunner

from chitty.cli import cli as cli_command
from chitty.mcp import create_server
from tests.conftest import CliRepo
from tests.support import CONFIG


def config_with(workflow: str) -> str:
    if 'workflow = "runner"\n' not in CONFIG:
        raise AssertionError("tests.support.CONFIG no longer pins workflow = runner")
    return CONFIG.replace('workflow = "runner"\n', f'workflow = "{workflow}"\n')


def listed_commands(help_text: str) -> set[str]:
    return set(re.findall(r"^  (\S+)", help_text, re.MULTILINE))


def tool_names(start: Path) -> set[str]:
    return {tool.name for tool in asyncio.run(create_server(start).list_tools())}


class WorkflowCommandsRepo(CliRepo):
    def write_config(self, workflow: str) -> None:
        (self.root / "chitty.toml").write_text(config_with(workflow))


@pytest.fixture
def workflow_commands(cli: CliRepo) -> WorkflowCommandsRepo:
    case = WorkflowCommandsRepo(cli.tmp, cli.root, cli.config_home)
    return case


def test_tickets_help_hides_run_and_next(workflow_commands: WorkflowCommandsRepo):
    """With `workflow = "tickets"`, help hides `run` and `next`, so people see only what works."""
    workflow_commands.write_config("tickets")
    commands = listed_commands(workflow_commands.run("--help").output)
    assert "run" not in commands
    assert "next" not in commands
    assert "list" in commands
    assert "add" in commands


def test_tickets_commands_refuse(
    workflow_commands: WorkflowCommandsRepo, subtests: pytest.Subtests
):
    """With `workflow = "tickets"`, `run` and `next` refuse with the setting to change,
    even for `--help`.
    """
    workflow_commands.write_config("tickets")
    for command in ("run", "next"):
        with subtests.test(command=command):
            for args in ([command], [command, "--json"], [command, "--help"]):
                with subtests.test(args=args):
                    result = CliRunner().invoke(cli_command, args)
                    assert result.exit_code == 1, result.output
                    assert (
                        f'chitty {command} needs workflow = "runner" in the Chitty config'
                        in result.stderr
                    )


def test_runner_help_lists_runner_commands(
    workflow_commands: WorkflowCommandsRepo, subtests: pytest.Subtests
):
    """With `workflow = "runner"`, `run` and `next` are listed and available."""
    workflow_commands.write_config("runner")
    commands = listed_commands(workflow_commands.run("--help").output)
    assert "run" in commands
    assert "next" in commands
    for command in ("run", "next"):
        with subtests.test(command=command):
            result = CliRunner().invoke(cli_command, [command])
            assert 'needs workflow = "runner"' not in result.output
            assert "No such command" not in result.output


def test_missing_config_keeps_commands_visible(
    workflow_commands: WorkflowCommandsRepo,
    subtests: pytest.Subtests,
    monkeypatch: pytest.MonkeyPatch,
):
    """Outside a Chitty repository, `run` and `next` stay visible, since no workflow is set."""
    (workflow_commands.root / "chitty.toml").unlink()
    outside = workflow_commands.tmp / "outside"
    outside.mkdir()
    monkeypatch.chdir(outside)
    commands = listed_commands(workflow_commands.run("--help").output)
    assert "run" in commands
    assert "next" in commands
    for command in ("run", "next"):
        with subtests.test(command=command):
            result = CliRunner().invoke(cli_command, [command])
            assert "No such command" not in result.output
            assert 'needs workflow = "runner"' not in result.output


def test_broken_config_keeps_help_available_and_reports_error(
    workflow_commands: WorkflowCommandsRepo,
):
    """A broken config still allows `--help`, and commands report the TOML error."""
    (workflow_commands.root / "chitty.toml").write_text("this is = not [valid toml\\n")
    commands = listed_commands(workflow_commands.run("--help").output)
    assert "run" in commands
    assert "next" in commands
    result = CliRunner().invoke(cli_command, ["next"])
    assert result.exit_code == 1
    assert "invalid TOML" in result.output


def test_mcp_next_follows_workflow(workflow_commands: WorkflowCommandsRepo):
    """The MCP `next` tool appears only with `workflow = "runner"`, matching the CLI."""
    workflow_commands.write_config("tickets")
    assert "next" not in tool_names(workflow_commands.root)
    workflow_commands.write_config("runner")
    assert "next" in tool_names(workflow_commands.root)


def test_mcp_outside_repository_lists_next(workflow_commands: WorkflowCommandsRepo):
    """Outside a Chitty repository, the MCP server still offers `next`."""
    (workflow_commands.root / "chitty.toml").unlink()
    assert "next" in tool_names(workflow_commands.root)


def test_add_default_status(workflow_commands: WorkflowCommandsRepo):
    from chitty import mcp
    from chitty.mcp import Status

    for workflow, default in (("runner", "to-plan"), ("tickets", "todo")):
        workflow_commands.write_config(workflow)
        for status in (None, "backlog", "to-plan", "planning", "todo"):
            args = ["add", f"CLI {workflow} {status}", "-d", "Description"]
            if status is not None:
                args += ["-s", status]
            assert workflow_commands.json(*args)["status"] == (status or default)
            if status is None:
                result = mcp.add(f"MCP {workflow}", description="Description")
            else:
                result = mcp.add(
                    f"MCP {workflow} {status}",
                    description="Description",
                    status=cast(Status, status),
                )
            assert result["status"] == (status or default)


def test_add_names_next_step(workflow_commands: WorkflowCommandsRepo):
    workflow_commands.write_config("runner")
    result = workflow_commands.run("add", "Default", "-d", "Description")
    assert result.stdout.startswith("added ")
    assert len(result.stdout.splitlines()) == 1
    assert "to-plan" in result.stderr and "chitty guide plan" in result.stderr
    for args in (("-s", "to-plan"), ("--json",)):
        result = workflow_commands.run("add", "Explicit or JSON", "-d", "Description", *args)
        assert result.stderr == ""
    workflow_commands.write_config("tickets")
    assert workflow_commands.run("add", "Tickets", "-d", "Description").stderr == ""
