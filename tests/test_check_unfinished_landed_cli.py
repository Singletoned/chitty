import os
import subprocess
from pathlib import Path

import pytest

from tests.conftest import CliRepo


class UnfinishedLandedCliRepo(CliRepo):
    cleanups: list

    def add_cleanup(self, function, *args, **kwargs) -> None:
        self.cleanups.append((function, args, kwargs))

    def set_up(self) -> None:
        self.git("init", "--quiet")
        self.git("config", "user.email", "test@example.com")
        self.git("config", "user.name", "Test")
        self.git("branch", "-M", "main")
        self.run("add", "-s", "todo", "Task", "-d", "Describe.")
        self.git("add", "--all")
        self.git("commit", "--quiet", "-m", "base")

    def git(self, *args: str) -> str:
        return subprocess.run(
            ["git", *args], cwd=self.root, check=True, capture_output=True, text=True
        ).stdout.strip()

    def commit_work(self, message: str = "Implement task\n\nTask: TASK-1") -> str:
        source = self.root / "src/x.py"
        source.parent.mkdir(exist_ok=True)
        source.write_text("pass\n")
        self.git("add", "src/x.py")
        self.git("commit", "--quiet", "-m", message)
        return self.git("rev-parse", "HEAD")


@pytest.fixture
def landed(cli: CliRepo):
    case = UnfinishedLandedCliRepo(cli.tmp, cli.root, cli.config_home)
    case.cleanups = []
    case.set_up()
    yield case
    for function, args, kwargs in reversed(case.cleanups):
        function(*args, **kwargs)


def test_warns_on_main_for_unfinished_landed_work(landed: UnfinishedLandedCliRepo):
    """`check` on `main` warns when a commit with work for a ticket landed while the ticket is
    unfinished, so bypassed reviews get noticed.
    """
    sha = landed.commit_work()
    result = landed.run("check")
    assert f"commit {sha[:10]} on main has work for TASK-1, which is todo" in result.output
    assert "TASK-1--task.md: warning:" in result.output


def test_no_warning_for_ticket_only_commit(landed: UnfinishedLandedCliRepo):
    """A commit that only touches the ticket file is not work, so ticket edits never trigger the
    warning.
    """
    landed.run("edit", "1", "--note", "Update.")
    landed.git("add", "chitty/tasks/TASK-1--task.md")
    landed.git("commit", "--quiet", "-m", "Update\n\nTask: TASK-1")
    assert "has work for TASK-1" not in landed.run("check").output


def test_no_warning_for_chitty_commit(landed: UnfinishedLandedCliRepo):
    """Commits Chitty itself made are not counted as work, so bookkeeping never triggers the
    warning.
    """
    landed.commit_work("chitty: update\n\nTask: TASK-1")
    assert "has work for TASK-1" not in landed.run("check").output


def test_no_warning_for_archived_ticket(landed: UnfinishedLandedCliRepo):
    """Archived tickets are not checked for landed work, so old history raises no warnings."""
    landed.commit_work()
    landed.run("archive", "1")
    assert "has work for TASK-1" not in landed.run("check").output


def test_no_warning_in_linked_worktree(landed: UnfinishedLandedCliRepo):
    """The landed-work warning is only given on `main`, so work in progress on a ticket branch is
    not flagged.
    """
    landed.commit_work()
    worktree = landed.tmp / "task-1"
    landed.git("worktree", "add", "--quiet", "-b", "task-1", str(worktree))
    landed.add_cleanup(landed.git, "worktree", "remove", "--force", str(worktree))
    previous = Path.cwd()
    try:
        os.chdir(worktree)
        assert "has work for TASK-1" not in landed.run("check").output
    finally:
        os.chdir(previous)
