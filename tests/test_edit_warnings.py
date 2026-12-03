import functools
import operator

from chitty.model import parse
from tests.conftest import CliRepo
from tests.test_mcp import call


class TestEditWarnings:
    def test_checkbox_criterion_text_warns_on_cli(self, cli: CliRepo):
        cli.run("add", "Ticket", "-d", "x", "--ac", "One", "--ac", "Two")
        cli.run("edit", "1", "--set-ac", "2", "Reworded", "--check", "2")
        criterion = cli.json("show", "1")["acceptance_criteria"][1]
        assert (criterion["text"], criterion["checked"]) == ("Reworded", True)
        result = cli.run("edit", "1", "--set-ac", "2", "[x] Reworded")
        assert "warning:" in result.output and "--check" in result.output
        assert cli.json("show", "1")["acceptance_criteria"][1]["text"] == "[x] Reworded"
        result = cli.run("add", "Other", "-d", "x", "--ac", "[x] Done")
        assert "warning:" in result.output and "--check" in result.output
        assert cli.json("show", "2")["acceptance_criteria"][0]["text"] == "[x] Done"
        result = cli.run("edit", "1", "--ac", " [ ] *extra*")
        assert "warning:" in result.output and "--check" in result.output
        assert "warning:" not in cli.run("edit", "1", "--ac", "[ ] extra", "--json").output
        assert (
            "warning:"
            not in cli.run("add", "JSON", "-d", "x", "--ac", "[X] extra", "--json").output
        )

    def test_checkbox_criterion_text_warns_on_mcp(self, cli: CliRepo):
        added = call("add", title="Ticket", description="x", ac=["[x] Done"])
        assert any("--check" in warning for warning in added["warnings"])
        edited = call("edit", id=added["id"], set_ac=[(1, "[x] Done")])
        assert any("--check" in warning for warning in edited["warnings"])


# Fixed examples exercise the status transitions and both front ends.
def test_warnings_on_checked_moves(cli: CliRepo):
    """Moving a ticket with too many criteria to `cold-read` or `todo` warns in the CLI and MCP (but
    not in JSON or on add), so oversized tickets get split.
    """
    criteria = functools.reduce(operator.iadd, (["--ac", f"Criterion {i}"] for i in range(6)), [])
    task = cli.json("add", "Ticket", "-s", "planning", "-d", "Description", *criteria)
    task_id = task["id"]
    for status in ("cold-read", "planning", "todo"):
        result = cli.run("edit", task_id, "-s", status)
        assert ("warning: 6 acceptance criteria" in result.output) == (status != "planning")
    assert (
        "warning: 6 acceptance criteria"
        not in cli.run("add", "Other", "-s", "todo", "-d", "Description", *criteria).output
    )
    cli.run("edit", task_id, "-s", "planning")
    result = call("edit", id=task_id, status="todo")
    assert any("warning: 6 acceptance criteria" in warning for warning in result["warnings"])
    assert "warnings" not in call("edit", id=task_id, status="planning")
    assert "warning:" not in cli.run("edit", task_id, "-s", "todo", "--json").output


def test_missing_dependency_refuses_move_without_changing_file(cli: CliRepo):
    """A move out of `planning` with an unknown dependency is refused and the file is left alone, so
    broken links never reach `todo`.
    """
    task = cli.json("add", "Ticket", "-s", "planning", "-d", "Description")
    from pathlib import Path

    path = Path(task["path"])
    path.write_text(parse(path.read_text()).with_field("depends_on", ["TASK-999999"]).render())
    result = cli.run("edit", task["id"], "-s", "todo", exit_code=1)
    assert "TASK-999999" in result.output
    assert parse(path.read_text()).frontmatter.status == "planning"
