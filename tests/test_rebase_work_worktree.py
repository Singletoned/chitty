import subprocess
from pathlib import Path
from unittest.mock import patch

import pytest

from chitty import git
from chitty.errors import ChittyError
from chitty.ids import TaskId
from chitty.run import _rebase_work_worktree


class RebaseRepo:
    """A repository with one commit and a `task-1` worktree helper."""

    def __init__(self, root: Path):
        self.root = root
        self.worktree = self.root / "worktree"
        self.repo = self.root / "repo"
        self.repo.mkdir()
        self.git("init", "-b", "main")
        self.git("config", "user.name", "Test")
        self.git("config", "user.email", "test@example.com")
        for name in ("a.txt", "b.txt"):
            (self.repo / name).write_text("original\n")
        self.git("add", ".")
        self.git("commit", "-m", "initial")

    def git(self, *args):
        return subprocess.run(
            ["git", *args], cwd=self.repo, check=True, capture_output=True, text=True
        ).stdout

    def fixture(self, conflict=False, ticket_conflict=False):
        if ticket_conflict:
            path = self.repo / "chitty/tasks/T.md"
            path.parent.mkdir(parents=True)
            path.write_text("original\n")
            self.git("add", ".")
            self.git("commit", "--amend", "--no-edit")
        self.git("branch", "task-1")
        self.git("worktree", "add", str(self.worktree), "task-1")
        (self.worktree / ("a.txt" if conflict else "b.txt")).write_text("branch\n")
        if ticket_conflict:
            (self.worktree / "chitty/tasks/T.md").write_text("branch\n")
        subprocess.run(
            ["git", "commit", "-am", "branch"], cwd=self.worktree, check=True, capture_output=True
        )
        (self.repo / "a.txt").write_text("main\n")
        if ticket_conflict:
            (self.repo / "chitty/tasks/T.md").write_text("main\n")
        self.git("commit", "-am", "main")

    def rebase(self):
        return _rebase_work_worktree(
            self.worktree, TaskId("TASK", 1), "main", stop_on_conflict=False
        )

    def assert_rebased(self):
        self.git("merge-base", "--is-ancestor", "main", "task-1")
        assert len(self.git("rev-list", "main..task-1").splitlines()) == 1

    def assert_no_ref(self):
        assert self.git("for-each-ref", "refs/chitty/stash/TASK-1") == ""


@pytest.fixture
def rebase_repo(tmp_path: Path) -> RebaseRepo:
    return RebaseRepo(tmp_path)


def test_clean(rebase_repo: RebaseRepo):
    rebase_repo.fixture()
    rebase_repo.rebase()
    rebase_repo.assert_rebased()


def test_saved_work(rebase_repo: RebaseRepo):
    rebase_repo.fixture()
    for name in ("b.txt", "s.txt", "u.txt"):
        (rebase_repo.worktree / name).write_text(name)
    subprocess.run(["git", "add", "s.txt"], cwd=rebase_repo.worktree, check=True)
    rebase_repo.rebase()
    rebase_repo.assert_rebased()
    for name in ("b.txt", "s.txt", "u.txt"):
        assert (rebase_repo.worktree / name).read_text() == name
    rebase_repo.assert_no_ref()


def test_conflict(rebase_repo: RebaseRepo):
    rebase_repo.fixture(conflict=True)
    tip = rebase_repo.git("rev-parse", "task-1")
    (rebase_repo.worktree / "u.txt").write_text("untracked")
    assert not rebase_repo.rebase()
    assert not git.rebase_in_progress(rebase_repo.worktree)
    assert rebase_repo.git("rev-parse", "task-1") == tip
    assert (rebase_repo.worktree / "u.txt").read_text() == "untracked"
    rebase_repo.assert_no_ref()


def test_stop_on_conflict(rebase_repo: RebaseRepo):
    rebase_repo.fixture(conflict=True)
    (rebase_repo.worktree / "u.txt").write_text("untracked")
    assert _rebase_work_worktree(
        rebase_repo.worktree, TaskId("TASK", 1), "main", stop_on_conflict=True
    )
    assert git.rebase_in_progress(rebase_repo.worktree)
    assert rebase_repo.git("for-each-ref", "refs/chitty/stash/TASK-1")
    assert not (rebase_repo.worktree / "u.txt").exists()


def test_stop_ticket_conflict(rebase_repo: RebaseRepo):
    rebase_repo.fixture(conflict=True, ticket_conflict=True)
    (rebase_repo.worktree / "u.txt").write_text("untracked")
    assert _rebase_work_worktree(
        rebase_repo.worktree, TaskId("TASK", 1), "main", stop_on_conflict=True
    )
    assert git.rebase_in_progress(rebase_repo.worktree)
    assert rebase_repo.git("for-each-ref", "refs/chitty/stash/TASK-1")


def test_stop_clean(rebase_repo: RebaseRepo):
    rebase_repo.fixture()
    (rebase_repo.worktree / "u.txt").write_text("untracked")
    assert not _rebase_work_worktree(
        rebase_repo.worktree, TaskId("TASK", 1), "main", stop_on_conflict=True
    )
    assert not git.rebase_in_progress(rebase_repo.worktree)
    assert (rebase_repo.worktree / "u.txt").read_text() == "untracked"


def test_failure(rebase_repo: RebaseRepo):
    rebase_repo.fixture()
    (rebase_repo.worktree / "u.txt").write_text("untracked")
    with (
        patch("chitty.run.git.rebase_onto", side_effect=ChittyError("boom")),
        pytest.raises(ChittyError, match="boom"),
    ):
        rebase_repo.rebase()
    assert (rebase_repo.worktree / "u.txt").read_text() == "untracked"
    rebase_repo.assert_no_ref()
