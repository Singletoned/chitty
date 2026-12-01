import json
import os

from tests.test_cli import CliTestCase
from tests.test_source_copy_errors import SourceCopyErrorChecks


class ListBranchChanges(CliTestCase):
    git = SourceCopyErrorChecks.git
    init_git = SourceCopyErrorChecks.init_git
    commit = SourceCopyErrorChecks.commit

    def fixture(self):
        self.init_git()
        for number in range(1, 4):
            path = self.root / f"chitty/tasks/TASK-{number}--example.md"
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(
                f"---\ntitle: A rather long title for ticket {number}\n"
                "status: todo\ncreated: 2026-01-01\n---\n\n## Description\n\nFixture.\n"
            )
        self.commit()
        self.git("switch", "-c", "plan/x")
        path = self.root / "chitty/tasks/TASK-1--example.md"
        path.write_text(path.read_text().replace("status: todo", "status: doing"))
        self.commit()
        self.git("switch", "main")
        self.git("switch", "-c", "plan/y")
        (self.root / "chitty/tasks/TASK-3--example.md").unlink()
        self.commit()
        self.git("switch", "main")

    def test_text_json_and_worktree(self):
        self.fixture()
        lines = self.run_cli("list").stdout.splitlines()
        for number in (1, 3):
            self.assertTrue(next(line for line in lines if f"TASK-{number}" in line).endswith("🌿"))
        self.assertFalse(next(line for line in lines if "TASK-2" in line).endswith("🌿"))
        items = {item["id"]: item for item in json.loads(self.run_cli("list", "--json").stdout)}
        for number in (1, 2, 3):
            shown = json.loads(self.run_cli("show", f"TASK-{number}", "--json").stdout)
            self.assertEqual(items[f"TASK-{number}"]["changed_on"], shown["changed_on"])
        self.assertEqual(items["TASK-3"]["changed_on"], [{"branch": "plan/y", "status": None}])
        worktree = self.root.parent / "plan-x-list"
        self.git("worktree", "add", str(worktree), "plan/x")
        os.chdir(worktree)
        try:
            self.assertNotIn("🌿", self.run_cli("list").stdout)
        finally:
            os.chdir(self.root)

    def test_narrow_width_preserves_marker(self):
        self.fixture()
        config = self.root / "chitty.toml"
        config.write_text(config.read_text().replace("format = 1", "format = 1\nlist_width = 35"))
        line = next(line for line in self.run_cli("list").stdout.splitlines() if "TASK-1" in line)
        self.assertTrue(line.endswith("🌿"))
        self.assertNotIn("A rather long title for ticket 1", line)
