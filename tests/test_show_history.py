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
from tests.test_cli import CliTestCase

TEXT = st.text(alphabet="abcdefghijklmnopqrstuvwxyz 0123456789", min_size=1).filter(
    lambda text: bool(text.strip())
)
ENTRY = st.one_of(
    st.just("- 2026-10-20 → backlog"),
    TEXT.map(lambda actor: f"- 2026-12-01T16:53:05Z {actor} todo → doing"),
    TEXT.map(lambda action: f"- 2026-12-01T16:53:05Z agent: {action.strip()}"),
)


class TestShowHistory(CliTestCase):
    @given(description=TEXT, notes=TEXT, plan=TEXT, entries=st.lists(ENTRY, min_size=1))
    def test_summary_replaces_only_history(self, description, notes, plan, entries):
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
        self.assertEqual(
            _format(stored, full_history=False),
            full.replace("## History\n\n" + "\n".join(entries), "## History\n\n" + summary),
        )

    def test_without_history_has_no_summary(self):
        task = new_task("Example", date(2026, 1, 1), "Description", [], {}).with_section(
            HISTORY, ""
        )
        stored = StoredTask(
            id=TaskId.parse("TASK-1"),
            task=task,
            path=Path("task.md"),
            context="default",
            archived=False,
        )
        self.assertNotIn("## History", _format(stored, full_history=False))
        self.assertEqual(_format(stored, full_history=False), _format(stored, full_history=True))

    def test_piped_show_summarises_history_unless_asked(self):
        self.run_cli("add", "Example", "-d", "Description")
        self.run_cli("edit", "TASK-1", "--note", "A note")
        with patch("chitty.cli._terminal_columns", return_value=None):
            summary = self.run_cli("show", "TASK-1").stdout
            full = self.run_cli("show", "TASK-1", "--history").stdout
            data = json.loads(self.run_cli("show", "TASK-1", "--json").stdout)
        entries = data["history"].splitlines()
        self.assertIn(f"{len(entries)} entries; last: {entries[-1][2:]}. ", summary)
        self.assertIn("`chitty show TASK-1 --history` prints all.", summary)
        self.assertIn("A note", summary)
        for entry in entries:
            self.assertIn(entry, full)
        self.assertEqual(self.run_cli("show", "TASK-1").stdout, full)


if __name__ == "__main__":
    unittest.main()
