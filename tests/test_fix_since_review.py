import os
import subprocess
import time

import pytest
from hypothesis import given
from hypothesis import strategies as st

from chitty.store import has_fix_since
from tests.conftest import DoingRepo


@given(
    st.integers(),
    st.lists(
        st.tuples(st.integers(), st.one_of(st.text(), st.text().map(lambda s: "chitty: " + s)))
    ),
)
def test_exactly_later_non_bookkeeping(failed_at, commits):
    """`has_fix_since` counts only commits after the failed review that are not `chitty:`
    bookkeeping, so ticket edits do not pass as fixes.
    """
    expected = any(t > failed_at and not s.startswith("chitty: ") for t, s in commits)
    assert has_fix_since(failed_at, commits) == expected


def test_failed_review_requires_new_commit_even_after_rebase(
    doing: DoingRepo, monkeypatch: pytest.MonkeyPatch
):
    """After a failed review, `review` needs a new fix commit; rebased `main` commits do not count,
    so unfixed work cannot go back for review.
    """
    doing.make_worktree()
    doing.git("commit", "--allow-empty", "-m", "old fix", cwd=doing.worktree)
    doing.run("edit", "TASK-1", "-s", "review")
    monkeypatch.setenv("CHITTY_ACTOR", "reviewer")
    doing.run("edit", "TASK-1", "-s", "doing", "--note", "Review failed (work): fix it")
    monkeypatch.setenv("CHITTY_ACTOR", "worker")
    history = doing.json("show", "TASK-1")["history"]
    failed_at = [line.split()[1] for line in history.splitlines() if "review → doing" in line][-1]
    head = doing.git("rev-parse", "HEAD", cwd=doing.worktree)
    ticket = doing.run("show", "TASK-1").output
    result = doing.run("edit", "TASK-1", "-s", "review", exit_code=1)
    assert (
        f"cannot move TASK-1 to review: no commit since the failed review at {failed_at}; "
        "commit the fix first" in result.output
    )
    assert head == doing.git("rev-parse", "HEAD", cwd=doing.worktree)
    assert ticket == doing.run("show", "TASK-1").output
    env = dict(os.environ, GIT_AUTHOR_DATE=f"@{int(time.time()) + 5} +0000")
    subprocess.run(
        ["git", "commit", "--allow-empty", "-m", "main change"],
        cwd=doing.root,
        env=env,
        check=True,
        capture_output=True,
    )
    doing.git("rebase", "main", cwd=doing.worktree)
    doing.run("edit", "TASK-1", "-s", "review", exit_code=1)
    env = dict(os.environ, GIT_AUTHOR_DATE=f"@{int(time.time()) + 5} +0000")
    subprocess.run(
        ["git", "commit", "--allow-empty", "-m", "fix"],
        cwd=doing.worktree,
        env=env,
        check=True,
        capture_output=True,
    )
    doing.run("edit", "TASK-1", "-s", "review")
