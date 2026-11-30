from chitty.model import parse
from tests.test_cli import CliTestCase
from tests.test_statuses_planning import call


class TestToApprove(CliTestCase):
    def test_planned_ticket_waits_for_approval(self):
        for index, via_mcp in enumerate((False, True), start=1):
            self.run_cli("add", f"Plan {index}", "-s", "planning", "-d", "x", "--ac", "Works")
            task_id = f"TASK-{index}"
            if via_mcp:
                call("edit", id=task_id, status="to-approve")
            else:
                self.run_cli("edit", task_id, "-s", "to-approve")
            self.assertIn("🛂 apprv", self.run_cli("list").stdout)
            self.assertIn(task_id, [task["id"] for task in call("list")])
            self.assertIn("no next ticket", self.run_cli("next", exit_code=3).stderr)
            if via_mcp:
                call("edit", id=task_id, status="todo")
            else:
                self.run_cli("edit", task_id, "-s", "todo")
            self.assertEqual(self.json("show", task_id)["status"], "todo")
            self.run_cli("edit", task_id, "-s", "planning")

    def test_move_to_approve_is_checked_like_todo(self):
        self.run_cli("add", "Oversized", "-s", "planning", "-d", "word " * 501)
        path = self.root / "chitty/tasks/TASK-1--oversized.md"
        task = parse(path.read_text()).with_section("Notes", "word " * 201)
        task = task.with_section(
            "History", "\n".join(["- 2026-01-01T00:00:00Z a planning → cold-read"] * 3)
        )
        path.write_text(task.render())
        approve = self.run_cli("edit", "TASK-1", "-s", "to-approve").stdout
        self.run_cli("edit", "TASK-1", "-s", "planning")
        todo = self.run_cli("edit", "TASK-1", "-s", "todo").stdout
        for warning in ("specification has", "notes have", "cold reads;"):
            self.assertIn(warning, approve)
            self.assertIn(warning, todo)
