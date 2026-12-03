import contextlib
import io
import re

from chitty.model import STATUSES
from tests.conftest import LandingRepo


def test_non_done_statuses_are_not_landed(landing: LandingRepo, subtests):
    """The runner lands only `done` tickets and says why it skipped others, so
    unreviewed work never reaches main.
    """
    task = next((landing.worktree / "chitty/tasks").glob("TASK-1--*.md"))
    for status in STATUSES:
        if status == "done":
            continue
        with subtests.test(status=status):
            task.write_text(
                re.sub(r"^status: .*$", f"status: {status}", task.read_text(), flags=re.MULTILINE)
            )
            landing.git("add", str(task), cwd=landing.worktree)
            landing.git(
                "commit", "--allow-empty", "--quiet", "-m", str(status), cwd=landing.worktree
            )
            main = landing.git("rev-parse", "main")
            branch = landing.git("rev-parse", landing.branch)
            stderr = io.StringIO()
            with contextlib.redirect_stderr(stderr):
                result = landing.land()
            assert not result
            assert landing.git("rev-parse", "main") == main
            assert landing.git("rev-parse", landing.branch) == branch
            assert landing.worktree.is_dir()
            assert f"not landing TASK-1: it is {status}" in stderr.getvalue()


def test_done_lands(landing: LandingRepo):
    """A `done` ticket lands and its worktree is removed."""
    landing.finish_ticket()
    assert landing.land()
    assert not landing.worktree.exists()
