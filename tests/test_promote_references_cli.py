import json

import pytest

from chitty.config import register_project
from tests.conftest import CliRepo


@pytest.fixture
def promote_references_cli_setup(cli: CliRepo):
    cli.run(
        "add",
        "First task",
        "-s",
        "planning",
        "-d",
        "Mentions TASK-2.",
        "--ac",
        "Mentions TASK-1, TASK-9 and TASK-2.",
    )
    cli.run("add", "Second task", "-s", "doing", "-d", "Work in progress.")


@pytest.mark.usefixtures("promote_references_cli_setup")
def test_promotion_omits_foreign_project_references(cli: CliRepo):
    """Promotion to `todo` lists referenced tickets but skips IDs qualified with another project's
    name.
    """
    register_project("other", cli.root)
    cli.run("edit", "TASK-1", "-d", "See other `TASK-9` and TASK-2.", "--set-ac", "1", "Done.")
    output = cli.run("edit", "TASK-1", "-s", "todo").stdout.splitlines()
    assert "TASK-2 doing Second task" in output
    assert not any(line.startswith("TASK-9 ") for line in output)


@pytest.mark.usefixtures("promote_references_cli_setup")
def test_promotion_lists_referenced_tasks_once_after_result(cli: CliRepo):
    """Promotion to `todo` prints the result, then each referenced ticket once with its status or
    `no such task`, so the planner can check its links.
    """
    output = cli.run("edit", "TASK-1", "-s", "todo").stdout.splitlines()
    assert len(output) == 3
    assert output[0].startswith("updated TASK-1 ")
    assert output[1:] == ["TASK-2 doing Second task", "TASK-9 no such task"]


@pytest.mark.usefixtures("promote_references_cli_setup")
def test_references_are_silent_except_for_first_textual_promotion(cli: CliRepo):
    """References print only on a move to `todo` in text output, not on later edits, other statuses
    or `--json`.
    """
    cli.run("edit", "TASK-1", "-s", "todo")
    assert cli.run("edit", "TASK-1", "-s", "todo").stdout == "unchanged TASK-1\n"
    output = cli.run("edit", "TASK-1", "--title", "Renamed").stdout
    assert output == f"updated TASK-1 {cli.root}/chitty/tasks/TASK-1--renamed.md actor test-agent\n"

    # A fresh task in planning exercises transitions that do not promote to todo.
    cli.run("add", "Third task", "-s", "planning", "-d", "See TASK-2.")
    output = cli.run("edit", "TASK-3", "-s", "doing").stdout
    assert (
        output == f"updated TASK-3 {cli.root}/chitty/tasks/TASK-3--third-task.md actor test-agent\n"
    )
    cli.run("add", "Fourth task", "-s", "planning", "-d", "See TASK-2.")
    output = cli.run("edit", "TASK-4", "-s", "todo", "--json").stdout
    assert json.loads(output)["status"] == "todo"
    assert "TASK-2 doing" not in output
    assert "TASK-9 no such task" not in output


@pytest.mark.usefixtures("promote_references_cli_setup")
def test_duplicate_reference_is_reported_without_failing_promotion(cli: CliRepo):
    """An unreadable referenced ticket is reported, but the promotion still succeeds."""
    original = cli.root / "chitty/tasks/TASK-2--second-task.md"
    (cli.root / "chitty/tasks/TASK-2--duplicate.md").write_text(original.read_text())
    result = cli.run("edit", "TASK-1", "-s", "todo")
    assert "TASK-2 unreadable: TASK-2 is used by more than one file" in result.output
    assert "TASK-9 no such task" in result.output
    assert "status: todo" in cli.run("show", "TASK-1").stdout
