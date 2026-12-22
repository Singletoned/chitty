import contextlib
import io
from dataclasses import dataclass
from pathlib import Path

import pytest

from chitty.run import _land_pending
from chitty.store import Repo
from tests.conftest import LandingRepo


@dataclass
class PendingSource:
    """A landing repository with `TASK-2`..`TASK-5`, and `TASK-5` in `doing` on its own branch."""

    landing: LandingRepo
    fifth: Path
    task: Path

    def git(self, *args: str, cwd: Path | None = None) -> str:
        return self.landing.git(*args, cwd=cwd)

    def set_status(self, status):
        text = self.task.read_text()
        for previous in ("todo", "doing", "done"):
            text = text.replace(f"status: {previous}", f"status: {status}")
        self.task.write_text(text)
        self.git("add", str(self.task), cwd=self.fifth)
        self.git("commit", "--quiet", "-m", f"{status}\n\nTask: TASK-5", cwd=self.fifth)

    def remote_at(self, tip):
        self.git("update-ref", "refs/remotes/origin/task-5", tip)

    def remote_done_ahead(self):
        original = self.task.read_text()
        self.task.write_text(original.replace("status: doing", "status: done"))
        self.git("add", str(self.task), cwd=self.fifth)
        tree = self.git("write-tree", cwd=self.fifth).strip()
        tip = self.git("rev-parse", "HEAD", cwd=self.fifth).strip()
        remote = self.git("commit-tree", tree, "-p", tip, "-m", "remote done").strip()
        self.git("reset", "--quiet", "HEAD", "--", str(self.task), cwd=self.fifth)
        self.task.write_text(original)
        self.remote_at(remote)

    def land_pending(self):
        stderr = io.StringIO()
        with contextlib.redirect_stderr(stderr):
            result = _land_pending(Repo.open(self.landing.root))
        return result, stderr.getvalue()


@pytest.fixture
def pending(landing: LandingRepo) -> PendingSource:
    for number in range(2, 6):
        landing.run("add", "-s", "todo", f"Ticket {number}", "-d", "Description.")
    fifth = landing.root / ".worktrees" / "task-5"
    landing.git("worktree", "add", "--quiet", "-b", "task-5", str(fifth))
    task = next((fifth / "chitty/tasks").glob("TASK-5--*.md"))
    source = PendingSource(landing, fifth, task)
    source.set_status("doing")
    return source


def test_remote_done_ahead_is_not_landed(pending: PendingSource):
    """The runner does not land a branch whose `done` status is read from a remote
    branch ahead of it, so it never lands work the local branch does not hold.
    """
    pending.remote_done_ahead()
    before = pending.git("rev-parse", "main")
    result, stderr = pending.land_pending()
    assert result is None
    assert "not landing task-5: TASK-5 is read from origin/task-5" in stderr
    assert pending.git("rev-parse", "main") == before


def test_local_done_ahead_lands(pending: PendingSource):
    """The runner lands a local branch that is `done` and ahead of its remote."""
    pending.remote_at(pending.git("rev-parse", "task-5").strip())
    pending.set_status("done")
    tip = pending.git("rev-parse", "task-5")
    result, _ = pending.land_pending()
    assert result is not None
    assert pending.git("rev-parse", "main") == tip


def test_equal_tips_land(pending: PendingSource):
    """The runner lands a `done` branch whose remote is at the same commit."""
    pending.set_status("done")
    pending.remote_at(pending.git("rev-parse", "task-5").strip())
    tip = pending.git("rev-parse", "task-5")
    result, _ = pending.land_pending()
    assert result is not None
    assert pending.git("rev-parse", "main") == tip


def test_no_remote_lands(pending: PendingSource):
    """The runner lands a `done` branch that has no remote."""
    pending.set_status("done")
    tip = pending.git("rev-parse", "task-5")
    result, _ = pending.land_pending()
    assert result is not None
    assert pending.git("rev-parse", "main") == tip


def test_skipped_branch_does_not_stop_next(pending: PendingSource):
    """A branch skipped for its remote does not stop the runner landing the next
    `done` branch.
    """
    pending.remote_done_ahead()
    pending.landing.run("add", "-s", "todo", "Sixth", "-d", "Description.")
    sixth = pending.landing.root / ".worktrees" / "task-6"
    pending.git("worktree", "add", "--quiet", "-b", "task-6", str(sixth))
    task = next((sixth / "chitty/tasks").glob("TASK-6--*.md"))
    task.write_text(task.read_text().replace("status: todo", "status: done"))
    pending.git("add", str(task), cwd=sixth)
    pending.git("commit", "--quiet", "-m", "done\n\nTask: TASK-6", cwd=sixth)
    result, stderr = pending.land_pending()
    assert result is not None
    assert str(result.action.id) == "TASK-6"
    assert "not landing task-5:" in stderr
