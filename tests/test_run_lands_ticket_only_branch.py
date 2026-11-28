import os
import stat
import subprocess
import sys
from unittest.mock import patch

from tests.test_cli import CliTestCase


class TestRunLandsTicketOnlyBranch(CliTestCase):
    def setUp(self):
        super().setUp()
        config = self.root / "chitty.toml"
        config.write_text(
            config.read_text().replace("autocommit = false", 'autocommit = true\nsetup = "true"')
        )
        self.git("init", "--quiet", "-b", "main")
        self.git("config", "user.email", "test@example.com")
        self.git("config", "user.name", "Test")
        self.git("add", "chitty.toml")
        self.git("commit", "--quiet", "-m", "configure")
        self.run_cli("init")
        self.run_cli("add", "Decision needed", "-d", "Description.")
        config.write_text(
            config.read_text().replace(
                'agent_command = "pi --chitty-{mode} {id}"',
                'agent_command = "fake {mode} {id}"',
            )
        )
        fake = self.root / "bin" / "fake"
        fake.parent.mkdir()
        fake.write_text(
            "#!" + sys.executable + "\n"
            "import os, subprocess\n"
            "from pathlib import Path\n"
            "subprocess.run(['chitty', 'edit', 'TASK-1', '-s', 'to-plan', "
            "'--note', 'Needs a decision.'], check=True)\n"
            "if os.environ.get('COMMIT_CODE'):\n"
            "    Path('code.txt').write_text('code\\n')\n"
            "    subprocess.run(['git', 'add', 'code.txt'], check=True)\n"
            "    subprocess.run(['git', 'commit', '-m', 'code'], check=True)\n"
            "if os.environ.get('DIRTY_WORKTREE'):\n"
            "    Path('dirty.txt').write_text('uncommitted\\n')\n"
        )
        fake.chmod(fake.stat().st_mode | stat.S_IXUSR)
        self.git("add", "--all")
        self.git("commit", "--quiet", "-m", "initial")
        self.path_patch = patch.dict(os.environ, {"PATH": f"{fake.parent}:{os.environ['PATH']}"})
        self.path_patch.start()
        self.addCleanup(self.path_patch.stop)

    def git(self, *args):
        return subprocess.run(
            ["git", *args], cwd=self.root, capture_output=True, text=True, check=True
        ).stdout

    def main_ticket(self):
        path = next((self.root / "chitty/tasks").glob("TASK-1--*.md"))
        return self.git("show", f"main:{path.relative_to(self.root)}")

    def test_ticket_only_return_lands(self):
        self.run_cli("run")
        self.assertIn("status: to-plan", self.main_ticket())
        self.assertIn("Needs a decision.", self.main_ticket())

    def test_dirty_worktree_reports_error_and_keeps_ticket_on_branch(self):
        with patch.dict(os.environ, {"DIRTY_WORKTREE": "1"}):
            result = self.run_cli("run")
        self.assertIn("not landed TASK-1: uncommitted changes", result.stderr)
        self.assertIn("status: todo", self.main_ticket())
        self.assertIn(
            "status: to-plan",
            self.git(
                "show",
                "task-1:chitty/tasks/"
                + next((self.root / "chitty/tasks").glob("TASK-1--*.md")).name,
            ),
        )

    def test_code_change_does_not_land(self):
        with patch.dict(os.environ, {"COMMIT_CODE": "1"}):
            self.run_cli("run")
        self.assertIn("status: todo", self.main_ticket())
        self.assertNotIn("Needs a decision.", self.main_ticket())
