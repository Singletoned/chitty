import os
import stat
import subprocess
import sys
from unittest.mock import patch

import pytest

from tests.conftest import CliRepo


class RunLandsTicketOnlyBranchRepo(CliRepo):
    cleanups: list

    def add_cleanup(self, function, *args, **kwargs) -> None:
        self.cleanups.append((function, args, kwargs))

    def set_up(self) -> None:
        config = self.root / "chitty.toml"
        config.write_text(
            config.read_text().replace("autocommit = false", 'autocommit = true\nsetup = "true"')
        )
        self.git("init", "--quiet", "-b", "main")
        self.git("config", "user.email", "test@example.com")
        self.git("config", "user.name", "Test")
        self.git("add", "chitty.toml")
        self.git("commit", "--quiet", "-m", "configure")
        self.run("init")
        self.run("add", "Decision needed", "-d", "Description.")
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
        self.add_cleanup(self.path_patch.stop)

    def git(self, *args):
        return subprocess.run(
            ["git", *args], cwd=self.root, capture_output=True, text=True, check=True
        ).stdout

    def main_ticket(self):
        path = next((self.root / "chitty/tasks").glob("TASK-1--*.md"))
        return self.git("show", f"main:{path.relative_to(self.root)}")


@pytest.fixture
def landing_run(cli: CliRepo):
    case = RunLandsTicketOnlyBranchRepo(cli.tmp, cli.root, cli.config_home)
    case.cleanups = []
    case.set_up()
    yield case
    for function, args, kwargs in reversed(case.cleanups):
        function(*args, **kwargs)


def test_ticket_only_return_lands(landing_run: RunLandsTicketOnlyBranchRepo):
    """A worker that only returns its ticket to `to-plan` has that change landed on `main`, so
    planners see the ticket and its note.
    """
    landing_run.run("run")
    assert "status: to-plan" in landing_run.main_ticket()
    assert "Needs a decision." in landing_run.main_ticket()


def test_dirty_worktree_reports_error_and_keeps_ticket_on_branch(
    landing_run: RunLandsTicketOnlyBranchRepo,
):
    """A ticket-only return with uncommitted files is not landed and says why, so uncommitted work
    is never thrown away.
    """
    with patch.dict(os.environ, {"DIRTY_WORKTREE": "1"}):
        result = landing_run.run("run")
    assert "not landed TASK-1: uncommitted changes" in result.stderr
    assert "status: todo" in landing_run.main_ticket()
    assert "status: to-plan" in landing_run.git(
        "show",
        "task-1:chitty/tasks/"
        + next((landing_run.root / "chitty/tasks").glob("TASK-1--*.md")).name,
    )


def test_code_change_returns_only_the_ticket(landing_run: RunLandsTicketOnlyBranchRepo):
    """Unreviewed code stays off main while the ticket returns to planning."""
    with patch.dict(os.environ, {"COMMIT_CODE": "1"}):
        landing_run.run("run")
    assert "status: to-plan" in landing_run.main_ticket()
    assert "Needs a decision." in landing_run.main_ticket()
    assert "Earlier work, oldest first" in landing_run.main_ticket()
    assert not (landing_run.root / "code.txt").exists()
    assert (
        subprocess.run(
            ["git", "show-ref", "--verify", "--quiet", "refs/heads/task-1"],
            cwd=landing_run.root,
            check=False,
        ).returncode
        == 1
    )
