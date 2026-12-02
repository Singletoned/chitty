import json
import os

from tests import support
from tests.test_cli import CliTestCase


class ListBranchChanges(CliTestCase):
    def git(self, *args: str) -> str:
        return support.git(self.root, *args)

    def init_git(self) -> None:
        support.init_git(self.root)

    def commit(self) -> None:
        support.commit_all(self.root)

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
            assert next(line for line in lines if f"TASK-{number}" in line).endswith("🌿")
        assert not next(line for line in lines if "TASK-2" in line).endswith("🌿")
        items = {item["id"]: item for item in json.loads(self.run_cli("list", "--json").stdout)}
        for number in (1, 2, 3):
            shown = json.loads(self.run_cli("show", f"TASK-{number}", "--json").stdout)
            assert items[f"TASK-{number}"]["changed_on"] == shown["changed_on"]
        assert items["TASK-3"]["changed_on"] == [{"branch": "plan/y", "status": None}]
        worktree = self.root.parent / "plan-x-list"
        self.git("worktree", "add", str(worktree), "plan/x")
        os.chdir(worktree)
        try:
            assert "🌿" not in self.run_cli("list").stdout
        finally:
            os.chdir(self.root)

    def test_narrow_width_preserves_marker(self):
        self.fixture()
        config = self.root / "chitty.toml"
        config.write_text(config.read_text().replace("format = 1", "format = 1\nlist_width = 35"))
        line = next(line for line in self.run_cli("list").stdout.splitlines() if "TASK-1" in line)
        assert line.endswith("🌿")
        assert "A rather long title for ticket 1" not in line
