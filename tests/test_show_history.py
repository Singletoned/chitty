import json
import unittest
from datetime import date
from pathlib import Path
from unittest.mock import patch

from hypothesis import given
from hypothesis import strategies as st

from chitty.cli import _format
from chitty.ids import TaskId
from chitty.model import HISTORY, NOTES, PLAN, new_task, parse
from chitty.store import StoredTask
from tests.conftest import CliRepo

TEXT = st.text(alphabet="abcdefghijklmnopqrstuvwxyz 0123456789", min_size=1).filter(
    lambda text: bool(text.strip())
)
ENTRY = st.one_of(
    st.just("- 2026-10-20 → backlog"),
    TEXT.map(lambda actor: f"- 2026-12-01T16:53:05Z {actor} todo → doing"),
    TEXT.map(lambda action: f"- 2026-12-01T16:53:05Z agent: {action.strip()}"),
)


@given(description=TEXT, notes=TEXT, plan=TEXT, entries=st.lists(ENTRY, min_size=1))
def test_summary_replaces_only_history(cli: CliRepo, description, notes, plan, entries):
    """The history summary replaces only the History section and gives the count and last entry,
    leaving the rest of the ticket untouched.
    """
    task = new_task("Property", date(2026, 1, 1), description, [], {})
    task = task.with_section(NOTES, notes).with_section(PLAN, plan)
    task = parse(task.with_section(HISTORY, "\n".join(entries)).render())
    stored = StoredTask(
        id=TaskId.parse("TASK-1"),
        task=task,
        path=Path("task.md"),
        context="default",
        archived=False,
    )
    full = _format(stored, full_history=True)
    summary = (
        f"{len(entries)} entries; last: {entries[-1][2:]}. "
        "`chitty show TASK-1 --history` prints all."
    )
    assert _format(stored, full_history=False) == full.replace(
        "## History\n\n" + "\n".join(entries), "## History\n\n" + summary
    )


def test_without_history_has_no_summary(cli: CliRepo):
    """A ticket with no history shows no History section and no summary."""
    task = new_task("Example", date(2026, 1, 1), "Description", [], {}).with_section(HISTORY, "")
    stored = StoredTask(
        id=TaskId.parse("TASK-1"),
        task=task,
        path=Path("task.md"),
        context="default",
        archived=False,
    )
    assert "## History" not in _format(stored, full_history=False)
    assert _format(stored, full_history=False) == _format(stored, full_history=True)


def test_piped_show_summarises_history_unless_asked(cli: CliRepo):
    """Piped `show` summarises the history unless `--history` is given, to save agents' context,
    while a terminal shows it all.
    """
    cli.run("add", "-s", "todo", "Example", "-d", "Description")
    cli.run("edit", "TASK-1", "--note", "A note")
    with patch("chitty.cli._terminal_columns", return_value=None):
        summary = cli.run("show", "TASK-1").stdout
        full = cli.run("show", "TASK-1", "--history").stdout
        data = json.loads(cli.run("show", "TASK-1", "--json").stdout)
    entries = data["history"].splitlines()
    assert f"{len(entries)} entries; last: {entries[-1][2:]}. " in summary
    assert "`chitty show TASK-1 --history` prints all." in summary
    assert "A note" in summary
    for entry in entries:
        assert entry in full
    assert cli.run("show", "TASK-1").stdout == full


if __name__ == "__main__":
    unittest.main()
