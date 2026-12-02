from contextlib import chdir
from pathlib import Path

import pytest
from click.testing import CliRunner

from chitty.cli import cli


@pytest.fixture
def runner() -> CliRunner:
    return CliRunner()


def test_setup_guide_works_without_a_repository(runner: CliRunner, tmp_path: Path):
    with chdir(tmp_path):
        result = runner.invoke(cli, ["guide", "setup"], catch_exceptions=False)
    assert result.exit_code == 0, result.output


def test_setup_is_not_ticket_specific(runner: CliRunner):
    result = runner.invoke(cli, ["guide", "setup", "TASK-1"])
    assert result.exit_code != 0
    assert "does not take a ticket ID" in result.output


def test_guide_help_names_roles_and_how_to_use_them(runner: CliRunner, subtests: pytest.Subtests):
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
