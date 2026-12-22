from datetime import UTC, datetime

from hypothesis import given, settings
from hypothesis import strategies as st

from chitty.ids import TaskId
from chitty.model import parse
from chitty.store import Edit
from tests import examples
from tests.conftest import CliRepo
from tests.ticket_strategies import ticket_texts


def test_add_edit_and_unset(cli: CliRepo):
    """`difficulty` can be set on add, changed with a history line, and cleared, and shows in text
    and JSON output.
    """
    cli.run("add", "-s", "todo", "T", "-d", "x", "-p", "low", "--difficulty", "high")
    path = next((cli.root / "chitty" / "tasks").glob("TASK-1--*.md"))
    assert "priority: low\ndifficulty: high\n" in path.read_text()
    assert "difficulty: high" in cli.run("show", "TASK-1").output
    assert cli.json("show", "TASK-1")["difficulty"] == "high"
    cli.run("edit", "TASK-1", "--difficulty", "low")
    assert "difficulty: low\n" in path.read_text()
    assert "changed difficulty" in path.read_text()
    cli.run("edit", "TASK-1", "--difficulty", "")
    assert "difficulty:" not in path.read_text()
    assert cli.json("show", "TASK-1")["difficulty"] is None


def test_invalid_options_do_not_write(cli: CliRepo):
    """An unknown `--difficulty` value is refused on add and edit before any file is written."""
    result = cli.run("add", "-s", "todo", "T", "-d", "x", "--difficulty", "hard", exit_code=2)
    assert "'hard' is not one of" in result.output
    assert not list((cli.root / "chitty" / "tasks").glob("TASK-*.md"))
    cli.run("add", "-s", "todo", "T", "-d", "x")
    path = next((cli.root / "chitty" / "tasks").glob("TASK-1--*.md"))
    before = path.read_bytes()
    result = cli.run("edit", "TASK-1", "--difficulty", "hard", exit_code=2)
    assert "'hard' is not one of" in result.output
    assert path.read_bytes() == before


def test_check_rejects_invalid_frontmatter(cli: CliRepo):
    """`chitty check` reports a hand-written bad `difficulty`, listing the allowed values."""
    cli.run("add", "-s", "todo", "T", "-d", "x")
    path = next((cli.root / "chitty" / "tasks").glob("TASK-1--*.md"))
    path.write_text(path.read_text().replace("status: todo\n", "status: todo\ndifficulty: hard\n"))
    result = cli.run("check", exit_code=1)
    assert "difficulty: Input should be 'low', 'medium' or 'high'" in result.output


@settings(max_examples=examples(50))
@given(ticket_texts([TaskId("TASK", 1)]), st.sampled_from(("low", "medium", "high", "")))
def test_apply_preserves_other_fields_and_sections(text, difficulty):
    """Editing `difficulty` changes only that field, so it never disturbs the rest of a ticket."""
    original = parse(text)
    changed = Edit(difficulty=difficulty).apply(original, datetime.now(UTC), "tester")
    before = original.as_dict()
    after = changed.as_dict()
    assert after.pop("difficulty") == (difficulty or None)
    before.pop("difficulty")
    assert after == before
