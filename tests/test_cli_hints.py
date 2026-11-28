from chitty.run import ERROR_RETRY
from tests.test_cli import CliTestCase


class TestCliHints(CliTestCase):
    def setUp(self):
        super().setUp()
        self.run_cli("add", "Ticket", "-d", "Description.")

    def test_update_points_to_edit(self):
        result = self.run_cli("update", "TASK-1", exit_code=2)
        self.assertIn("use `chitty edit`", result.output)

    def test_edit_accepts_short_title_option(self):
        self.run_cli("edit", "TASK-1", "-t", "Renamed")
        self.assertIn("title: Renamed", self.run_cli("show", "TASK-1").output)

    def test_note_accepts_note_file(self):
        (self.root / "note.md").write_text("From a file.\n")
        self.run_cli("note", "TASK-1", "--note-file", "note.md")
        self.assertIn("From a file.", self.run_cli("show", "TASK-1").output)

    def test_missing_transition_note_says_to_combine(self):
        self.run_cli("note", "TASK-1", "An earlier note.")
        result = self.run_cli("edit", "TASK-1", "-s", "blocked", exit_code=1)
        self.assertIn("in the same `chitty edit` command", result.output)


class TestErrorRetryWording(CliTestCase):
    def test_retry_line_mentions_blocking(self):
        self.assertIn("`blocked`", ERROR_RETRY)
