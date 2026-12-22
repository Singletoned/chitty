from unittest.mock import patch

from tests.conftest import CliRepo


def test_list_marks_open_questions(cli: CliRepo):
    cli.run("add", "-s", "todo", "A", "-d", "x")
    cli.run("add", "-s", "todo", "B", "-d", "x")
    cli.run("edit", "TASK-1", "--question", "Who?", "--question", "When?")

    lines = cli.run("list").stdout.splitlines()
    assert next(line for line in lines if "TASK-1" in line).endswith("❓")
    assert "❓" not in next(line for line in lines if "TASK-2" in line)
    with patch("chitty.cli._terminal_columns", return_value=None):
        lines = cli.run("list").stdout.splitlines()
        assert "TASK-1 A | 2 open questions" in lines
        assert "TASK-2 B" in lines
        cli.run("edit", "TASK-1", "--answer", "1", "Me.")
        assert "TASK-1 A | 1 open question" in cli.run("list").stdout.splitlines()
        cli.run("edit", "TASK-1", "--answer", "2", "Now.")
        assert "TASK-1 A" in cli.run("list").stdout.splitlines()
    assert "❓" not in next(
        line for line in cli.run("list").stdout.splitlines() if "TASK-1" in line
    )
