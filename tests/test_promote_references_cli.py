import json

from chitty.config import register_project
from tests.test_cli import CliTestCase


class TestPromoteReferencesCli(CliTestCase):
    def setUp(self):
        super().setUp()
        self.run_cli(
            "add",
            "First task",
            "-s",
            "planning",
            "-d",
            "Mentions TASK-2.",
            "--ac",
            "Mentions TASK-1, TASK-9 and TASK-2.",
        )
        self.run_cli("add", "Second task", "-s", "doing", "-d", "Work in progress.")

    def test_promotion_omits_foreign_project_references(self):
        register_project("other", self.root)
        self.run_cli(
            "edit", "TASK-1", "-d", "See other `TASK-9` and TASK-2.", "--set-ac", "1", "Done."
        )
        output = self.run_cli("edit", "TASK-1", "-s", "todo").stdout.splitlines()
        assert "TASK-2 doing Second task" in output
        assert not any(line.startswith("TASK-9 ") for line in output)

    def test_promotion_lists_referenced_tasks_once_after_result(self):
        output = self.run_cli("edit", "TASK-1", "-s", "todo").stdout.splitlines()
        assert len(output) == 3
        assert output[0].startswith("updated TASK-1 ")
        assert output[1:] == ["TASK-2 doing Second task", "TASK-9 no such task"]

    def test_references_are_silent_except_for_first_textual_promotion(self):
        self.run_cli("edit", "TASK-1", "-s", "todo")
        assert self.run_cli("edit", "TASK-1", "-s", "todo").stdout == "unchanged TASK-1\n"
        output = self.run_cli("edit", "TASK-1", "--title", "Renamed").stdout
        assert (
            output
            == f"updated TASK-1 {self.root}/chitty/tasks/TASK-1--renamed.md actor test-agent\n"
        )

        # A fresh task in planning exercises transitions that do not promote to todo.
        self.run_cli("add", "Third task", "-s", "planning", "-d", "See TASK-2.")
        output = self.run_cli("edit", "TASK-3", "-s", "doing").stdout
        assert (
            output
            == f"updated TASK-3 {self.root}/chitty/tasks/TASK-3--third-task.md actor test-agent\n"
        )
        self.run_cli("add", "Fourth task", "-s", "planning", "-d", "See TASK-2.")
        output = self.run_cli("edit", "TASK-4", "-s", "todo", "--json").stdout
        assert json.loads(output)["status"] == "todo"
        assert "TASK-2 doing" not in output
        assert "TASK-9 no such task" not in output

    def test_duplicate_reference_is_reported_without_failing_promotion(self):
        original = self.root / "chitty/tasks/TASK-2--second-task.md"
        (self.root / "chitty/tasks/TASK-2--duplicate.md").write_text(original.read_text())
        result = self.run_cli("edit", "TASK-1", "-s", "todo")
        assert "TASK-2 unreadable: TASK-2 is used by more than one file" in result.output
        assert "TASK-9 no such task" in result.output
        assert "status: todo" in self.run_cli("show", "TASK-1").stdout
