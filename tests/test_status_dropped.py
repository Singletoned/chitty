from unittest import mock

from chitty.ids import TaskId
from chitty.model import STATUSES, parse
from chitty.store import Repo
from tests.support import CONFIG
from tests.test_backlog_context import BACKLOG
from tests.test_cli import CliTestCase


class TestDroppedStatus(CliTestCase):
    def test_add_dropped_is_refused(self):
        config = self.root / "chitty.toml"
        config.write_text(config.read_text() + BACKLOG)
        for args in (("T", "-d", "x"), ("Idea", "-c", "backlog")):
            with self.subTest(args=args):
                before = {
                    p: p.read_bytes() for p in (self.root / "chitty").rglob("*") if p.is_file()
                }
                result = self.run_cli("add", *args, "-s", "dropped", exit_code=1)
                self.assertIn(
                    "create the ticket, then drop it with chitty edit -s dropped --summary",
                    result.stderr,
                )
                after = {
                    p: p.read_bytes() for p in (self.root / "chitty").rglob("*") if p.is_file()
                }
                self.assertEqual(before, after)

    def test_backlog_ticket_cannot_be_dropped(self):
        config = self.root / "chitty.toml"
        config.write_text(config.read_text() + BACKLOG)
        with mock.patch("chitty.store._random_number", return_value=48213907):
            self.run_cli("add", "Idea", "-c", "backlog")
        path = self.root / "chitty/backlog/BACKLOG-48213907--idea.md"
        before = path.read_bytes()
        result = self.run_cli(
            "edit", "BACKLOG-48213907", "-s", "dropped", "--summary", "x", exit_code=1
        )
        self.assertIn("chitty move BACKLOG-48213907 tasks", result.stderr)
        self.assertEqual(path.read_bytes(), before)

    def add_ticket(self, title: str):
        self.run_cli("add", title, "-d", "x")
        return next((self.root / "chitty" / "tasks").glob(f"TASK-*--{title.lower()}.md"))

    def test_edit_to_dropped(self):
        path = self.add_ticket("Alpha")
        original = path.read_text()
        for status in (
            "backlog",
            "to-plan",
            "planning",
            "cold-read",
            "todo",
            "doing",
            "blocked",
            "error",
            "review",
        ):
            with self.subTest(status=status):
                path.write_text(original.replace("status: todo\n", f"status: {status}\n"))
                self.run_cli(
                    "edit", "TASK-1", "-s", "dropped", "--summary", "Superseded by TASK-2."
                )
                task = parse(path.read_text())
                self.assertEqual(task.frontmatter.status, "dropped")
                self.assertEqual((task.section("Summary") or "").strip(), "Superseded by TASK-2.")

    def test_done_cannot_be_dropped(self):
        path = self.add_ticket("Alpha")
        path.write_text(path.read_text().replace("status: todo\n", "status: done\n"))
        before = path.read_bytes()
        result = self.run_cli("edit", "TASK-1", "-s", "dropped", "--summary", "reason", exit_code=1)
        self.assertIn("TASK-1 is done; it cannot be dropped", result.output)
        self.assertEqual(path.read_bytes(), before)

    def test_dropping_requires_summary(self):
        path = self.add_ticket("Alpha")
        original = path.read_text()
        cases = (
            ("todo", None, ("-s", "dropped")),
            ("todo", "reason", ("-s", "dropped", "--summary", "")),
            ("todo", None, ("-s", "dropped", "--summary", "   ")),
            ("dropped", "reason", ("--summary", "")),
            ("dropped", "\n\n", ("--note", "x")),
            ("dropped", None, ("--note", "x")),
        )
        for status, summary, args in cases:
            with self.subTest(status=status, summary=summary, args=args):
                text = original.replace("status: todo\n", f"status: {status}\n")
                if summary is not None:
                    text = text.replace("## History", f"## Summary\n\n{summary}\n\n## History")
                path.write_text(text)
                before = path.read_bytes()
                result = self.run_cli("edit", "TASK-1", *args, exit_code=1)
                self.assertIn("dropping TASK-1 needs a --summary saying why", result.output)
                self.assertEqual(path.read_bytes(), before)

    def test_existing_summary_allows_drop(self):
        path = self.add_ticket("Alpha")
        self.run_cli("edit", "TASK-1", "--summary", "reason")
        self.run_cli("edit", "TASK-1", "-s", "dropped")
        self.assertEqual(parse(path.read_text()).frontmatter.status, "dropped")

    def test_edit_from_dropped_to_todo(self):
        path = self.add_ticket("Alpha")
        path.write_text(path.read_text().replace("status: todo\n", "status: dropped\n"))
        self.run_cli("edit", "TASK-1", "-s", "todo")
        self.assertIn("status: todo\n", path.read_text())

    def test_list_dropped(self):
        path = self.add_ticket("Alpha")
        path.write_text(path.read_text().replace("status: todo\n", "status: dropped\n"))
        self.assertNotIn("TASK-1", self.run_cli("list").stdout)
        listed = self.run_cli("list", "-s", "dropped").stdout
        self.assertIn("TASK-1", listed)
        self.assertIn("🚫", listed)
        self.assertIn("drop", listed)

    def test_archive_dropped_refused_in_both_modes(self):
        path = self.add_ticket("Alpha")
        path.write_text(path.read_text().replace("status: todo\n", "status: dropped\n"))
        original = path.read_bytes()
        for mode in ("delete", "move"):
            with self.subTest(mode=mode):
                (self.root / "chitty.toml").write_text(f'archive = "{mode}"\n' + CONFIG)
                result = self.run_cli("archive", "TASK-1", exit_code=1)
                self.assertIn(
                    "TASK-1 is dropped; dropped tickets are kept visible and cannot be archived",
                    result.stderr,
                )
                self.assertEqual(path.read_bytes(), original)

    def test_restore_previously_archived_dropped_ticket(self):
        path = self.add_ticket("Alpha")
        self.run_cli("archive", "TASK-1")
        archived = self.root / "chitty" / "tasks" / "archive" / path.name
        archived.write_text(archived.read_text().replace("status: todo\n", "status: dropped\n"))
        Repo.open(self.root).restore(TaskId("TASK", 1))
        self.assertIn("status: dropped\n", path.read_text())

    def test_status_round_trip(self):
        path = self.add_ticket("Alpha")
        original = path.read_text()
        for status in ("dropped", *STATUSES):
            with self.subTest(status=status):
                text = original.replace("status: todo\n", f"status: {status}\n")
                self.assertEqual(parse(text).render(), text)

    def test_dropped_dependency_remains_unmet(self):
        first = self.add_ticket("Alpha")
        first.write_text(first.read_text().replace("status: todo\n", "status: dropped\n"))
        second = self.add_ticket("Beta")
        second.write_text(second.read_text().replace("created:", "depends_on: [TASK-1]\ncreated:"))
        self.add_ticket("Gamma")
        self.assertEqual(self.run_cli("next", "--mode", "work").stdout, "work TASK-3\n")
