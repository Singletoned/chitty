from contextlib import chdir
from pathlib import Path

import pytest
from click.testing import CliRunner

from chitty.cli import cli


@pytest.fixture
def runner() -> CliRunner:
    return CliRunner()


def test_setup_guide_works_without_a_repository(runner: CliRunner, tmp_path: Path):
    """`chitty guide setup` works outside a repo, since it explains how to set one up."""
    with chdir(tmp_path):
        result = runner.invoke(cli, ["guide", "setup"], catch_exceptions=False)
    assert result.exit_code == 0, result.output


def test_setup_is_not_ticket_specific(runner: CliRunner):
    """`chitty guide setup` refuses a ticket ID rather than ignoring it."""
    result = runner.invoke(cli, ["guide", "setup", "TASK-1"])
    assert result.exit_code != 0
    assert "does not take a ticket ID" in result.output


def test_guide_help_names_roles_and_how_to_use_them(runner: CliRunner, subtests: pytest.Subtests):
    """`chitty guide --help` shows how to call each role guide, so agents can find the right one."""
    output = runner.invoke(cli, ["guide", "--help"]).output
    for example in (
        "chitty guide",
        "chitty guide setup",
        "chitty guide work TASK-12",
        "chitty guide review TASK-12",
        "chitty guide plan",
        "chitty guide cold-read TASK-12",
    ):
        with subtests.test(example=example):
            assert example in output
