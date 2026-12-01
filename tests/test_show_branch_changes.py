import json
import os
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from hypothesis import given, settings
from hypothesis import strategies as st

from chitty import mcp
from chitty.ids import TaskId
from chitty.store import Repo
from tests import examples
from tests.test_cli import CliTestCase
from tests.test_source_copy_errors import SourceCopyErrorChecks


class ShowBranchChanges(CliTestCase):
    git = SourceCopyErrorChecks.git
    init_git = SourceCopyErrorChecks.init_git
    commit = SourceCopyErrorChecks.commit

    def fixture(self):
        self.init_git()
        path = self.root / "chitty/tasks/TASK-1--example.md"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(
            "---\ntitle: example\nstatus: backlog\ncreated: 2026-01-01\n---\n"
            "\n## Description\n\nFixture.\n"
        )
        self.commit()
        self.git("branch", "behind")
        path.write_text(path.read_text().replace("backlog", "doing"))
        self.commit()
        self.git("switch", "-c", "plan/x")
        path.write_text(path.read_text().replace("doing", "todo"))
        self.commit()
        self.git("switch", "main")
        self.git("switch", "-c", "plan/y")
        path.unlink()
        self.commit()
        self.git("switch", "behind")
        (self.root / "other").write_text("other")
        self.commit()
        self.git("switch", "--orphan", "orphan")
        self.commit()
        self.git("switch", "main")

    @settings(max_examples=examples(50), deadline=None)
    @given(
        st.lists(
            st.tuples(
                st.integers(min_value=0, max_value=2),
                st.sampled_from(["todo", "doing", "backlog", "delete", "leave"]),
            ),
            min_size=1,
            max_size=4,
        )
    )
    def test_branch_changes_property(self, branches):
        with TemporaryDirectory() as directory:
            root = Path(directory)

            def git(*args):
                return subprocess.run(
                    ["git", *args], cwd=root, check=True, capture_output=True, text=True
                ).stdout.strip()

            git("init", "-b", "main")
            git("config", "user.name", "Test")
            git("config", "user.email", "test@example.com")
            path = root / "chitty/tasks/TASK-1--example.md"
            path.parent.mkdir(parents=True)

            def ticket(status):
                path.write_text(
                    f"---\ntitle: example\nstatus: {status}\ncreated: 2026-01-01\n---\n"
                    "\n## Description\n\nFixture.\n"
                )

            commits = []
            for status in ("backlog", "todo", "doing"):
                ticket(status)
                git("add", "-A")
                git("commit", "-m", status)
                commits.append(git("rev-parse", "HEAD"))
            expected = []
            for number, (split, action) in enumerate(branches):
                name = f"plan/b{number}"
                git("switch", "-c", name, commits[split])
                if action == "delete":
                    path.unlink()
                elif action != "leave":
                    ticket(action)
                (root / f"other{number}").write_text("other")
                git("add", "-A")
                git("commit", "-m", name)
                if action == "delete":
                    expected.append((name, None))
                elif (
                    action not in ("leave", "doing")
                    and action != ("backlog", "todo", "doing")[split]
                ):
                    expected.append((name, action))
            git("switch", "main")
            repo = Repo(root, Repo.open(self.root).config)
            actual = repo.branch_changes(TaskId.parse("TASK-1"))
            self.assertEqual([(c.branch, c.status) for c in actual], expected)

    def test_text(self):
        self.fixture()
        lines = self.run_cli("show", "TASK-1").stdout.splitlines()
        self.assertEqual(
            [x for x in lines if x.startswith("changed on ")],
            ["changed on plan/x: todo", "changed on plan/y: deleted"],
        )

    def test_json_and_mcp(self):
        self.fixture()
        expected = [{"branch": "plan/x", "status": "todo"}, {"branch": "plan/y", "status": None}]
        result = json.loads(self.run_cli("show", "TASK-1", "--json").stdout)
        with patch.object(mcp, "_repo", return_value=Repo.open(self.root)):
            actual = mcp.show("TASK-1")
        self.assertEqual(result["changed_on"], expected)
        self.assertEqual(actual["changed_on"], expected)

    def test_changed_path_with_newline_and_rename(self):
        self.fixture()
        self.git("switch", "plan/x")
        old = self.root / "chitty/tasks/TASK-1--example.md"
        new = self.root / "chitty/line\nbreak/TASK-1--example.md"
        new.parent.mkdir()
        old.rename(new)
        self.commit()
        self.git("switch", "main")
        changes = Repo.open(self.root).branch_changes(TaskId.parse("TASK-1"))
        self.assertEqual(
            [(c.branch, c.status) for c in changes], [("plan/x", "todo"), ("plan/y", None)]
        )

    def test_remote_twin_and_cache_invalidation(self):
        self.fixture()
        repo = Repo.open(self.root)
        task_id = TaskId.parse("TASK-1")
        self.assertEqual([c.branch for c in repo.branch_changes(task_id)], ["plan/x", "plan/y"])
        self.git("update-ref", "refs/remotes/origin/plan/x", self.git("rev-parse", "plan/x"))
        repo._invalidate()
        self.assertEqual(
            [c.branch for c in repo.branch_changes(task_id)],
            ["origin/plan/x", "plan/x", "plan/y"],
        )

    def test_off_main(self):
        self.fixture()
        worktree = self.root.parent / "plan-x"
        self.git("worktree", "add", str(worktree), "plan/x")
        os.chdir(worktree)
        try:
            self.assertNotIn("changed on ", self.run_cli("show", "TASK-1").stdout)
            self.assertEqual(Repo.open(worktree).branch_changes(TaskId.parse("TASK-1")), [])
        finally:
            os.chdir(self.root)
