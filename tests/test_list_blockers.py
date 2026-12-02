import subprocess

from tests.test_cli import CliTestCase


class TestListBlockers(CliTestCase):
    def seed_blockers(self, tickets):
        self.git("init", "--quiet", "-b", "main")
        self.git("config", "user.email", "test@example.com")
        self.git("config", "user.name", "Test")
        for title, status, priority, dependencies in tickets:
            self.run_cli("add", title, "-d", "Description.")
        self.git("add", ".")
        self.git("commit", "--quiet", "-m", "seed tickets")
        for number, (title, status, priority, dependencies) in enumerate(tickets, 1):
            path = self.root / f"chitty/tasks/TASK-{number}--{title.lower().replace(' ', '-')}.md"
            text = path.read_text().replace("status: todo", f"status: {status}")
            if priority:
                text = text.replace("created:", f"priority: {priority}\ncreated:")
            if dependencies:
                refs = "".join(f"  - TASK-{ref}\n" for ref in dependencies)
                text = text.replace("created:", f"depends_on:\n{refs}created:")
            path.write_text(text)

    def test_blockers_option_lists_chain_ends(self):
        self.seed_blockers(
            [
                ("First", "planning", None, []),
                ("Second", "todo", None, [1]),
                ("Third", "todo", None, [2]),
                ("Fourth", "todo", None, [2]),
            ]
        )
        self.assertEqual(
            self.run_cli("list", "--blockers").stdout,
            "TASK-1 [planning] First | holds up 3: TASK-2, TASK-3, TASK-4\n",
        )

    def test_blockers_option_order_and_json(self):
        self.seed_blockers(
            [
                ("Low", "planning", "low", []),
                ("High dependent", "todo", "high", [1]),
                ("Medium", "planning", "medium", []),
                ("Dependent four", "todo", None, [3]),
                ("Dependent five", "todo", None, [3]),
            ]
        )
        rows = self.json("list", "--blockers")
        self.assertEqual(
            rows,
            [
                {
                    "id": "TASK-1",
                    "status": "planning",
                    "title": "Low",
                    "priority": "low",
                    "holds_up": ["TASK-2"],
                },
                {
                    "id": "TASK-3",
                    "status": "planning",
                    "title": "Medium",
                    "priority": "medium",
                    "holds_up": ["TASK-4", "TASK-5"],
                },
            ],
        )
        self.assertEqual(
            [line.split()[0] for line in self.run_cli("list", "--blockers").stdout.splitlines()],
            ["TASK-1", "TASK-3"],
        )

    def test_blockers_option_respects_filters(self):
        self.seed_blockers(
            [
                ("Planning", "planning", None, []),
                ("Dependent", "todo", None, [1]),
                ("Owned", "doing", None, []),
                ("Other dependent", "todo", None, [3]),
            ]
        )
        self.assertEqual(
            self.run_cli("list", "--blockers", "-s", "planning").stdout,
            "TASK-1 [planning] Planning | holds up 1: TASK-2\n",
        )
        self.assertEqual(self.json("list", "--blockers", "--search", "missing"), [])

    def seed_list_blocker_fixture(self):
        self.git("init", "--quiet", "-b", "main")
        self.git("config", "user.email", "test@example.com")
        self.git("config", "user.name", "Test")
        tickets = [
            ("Blocker one", "planning", None),
            ("Dependent two", "todo", None),
            ("Dependent three", "planning", None),
            ("Done four", "done", None),
            ("No dependent five", "planning", None),
            ("Owned six", "doing", "agent"),
            ("Dependent seven", "todo", None),
            ("Backlog eight", "backlog", None),
            ("Blocked nine", "blocked", None),
        ]
        for title, status, owner in tickets:
            command = ["add", title, "-d", "Description."]
            if owner:
                command.extend(("--owner", owner))
            self.run_cli(*command)
        self.git("add", ".")
        self.git("commit", "--quiet", "-m", "seed list blocker fixture")
        dependencies = {2: [1], 3: [1, 2], 4: [5], 7: [6], 8: [9]}
        for number, (title, status, _) in enumerate(tickets, 1):
            path = self.root / f"chitty/tasks/TASK-{number}--{title.lower().replace(' ', '-')}.md"
            text = path.read_text().replace("status: todo", f"status: {status}")
            if number in dependencies:
                refs = "".join(f"  - TASK-{ref}\n" for ref in dependencies[number])
                text = text.replace("created:", f"depends_on:\n{refs}created:")
            path.write_text(text)
        self.git("add", ".")
        self.git("commit", "--quiet", "-m", "add blocker fixture relationships")

    def test_blockers_are_visible_across_list_filters(self):
        self.seed_list_blocker_fixture()
        lines = self.run_cli("list", "--all").stdout.splitlines()
        expected = [
            "TASK-8  💤 bklog  🔗      Backlog eight",
            "TASK-1  📝 plnng      🚧  Blocker one",
            "TASK-3  📝 plnng  🔗      Dependent three",
            "TASK-5  📝 plnng          No dependent five",
            "TASK-2  📋 todo   🔗      Dependent two",
            "TASK-7  📋 todo   🔗      Dependent seven",
            "TASK-6  🔨 doing  👤  🚧  Owned six",
            "TASK-9  ⛔ blckd      🚧  Blocked nine",
            "TASK-4  ✅ done           Done four",
        ]
        self.assertEqual(lines, expected)
        for args in (("list", "-s", "planning"), ("list", "--search", "Blocker one")):
            self.assertIn("🚧", self.run_cli(*args).stdout)
        task = next(item for item in self.json("list") if item["id"] == "TASK-1")
        self.assertIsNone(task["skipped"])

    def test_no_blocker_cell_without_blockers(self):
        self.seed_blockers([("First", "todo", None, []), ("Second", "todo", None, [])])
        self.assertEqual(
            self.run_cli("list").stdout.splitlines(),
            [
                "TASK-1  📋 todo   First",
                "TASK-2  📋 todo   Second",
            ],
        )

    def test_blocker_cell_without_marker_cell(self):
        self.seed_blockers([("First", "todo", None, []), ("Second", "todo", None, [1])])
        lines = self.run_cli("list", "--search", "First").stdout.splitlines()
        self.assertEqual(lines, ["TASK-1  📋 todo   🚧  First"])

    def test_plain_output_shows_blocking_field(self):
        from unittest.mock import patch

        self.seed_list_blocker_fixture()
        with patch("chitty.cli._terminal_columns", return_value=None):
            lines = self.run_cli("list", "--all").stdout.splitlines()
        self.assertIn("TASK-6 Owned six | agent | blocking", lines)
        self.assertIn("TASK-1 Blocker one | blocking", lines)

    def git(self, *args: str) -> None:
        subprocess.run(["git", *args], cwd=self.root, check=True, capture_output=True, text=True)
