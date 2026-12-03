import os
import sys

import pytest

from chitty.errors import ChittyError
from chitty.store import Repo, ticket_action
from tests.conftest import ReviewMergeRepo


def return_from(review_repo: ReviewMergeRepo, source):
    review_repo.run("edit", "1", "--ac", "Contract", "--owner", "worker")
    review_repo.git("switch", "--quiet", "-c", "task-1")
    (review_repo.root / "work.txt").write_text("Partial implementation\n")
    review_repo.git("add", "work.txt")
    review_repo.git("commit", "--quiet", "-m", "partial implementation\n\nTask: TASK-1")
    review_repo.run("edit", "1", "-s", "doing")
    if source == "review":
        review_repo.run("edit", "1", "-s", "review")
    review_repo.git("switch", "--quiet", "main")
    main_head = review_repo.git("rev-parse", "main")
    log = review_repo.logs / "return.log"
    fake = review_repo.tmp / "bin" / "fake"
    fake.write_text(
        f"#!{sys.executable}\n"
        "import subprocess, sys\n"
        "from pathlib import Path\n"
        f"with Path({str(log)!r}).open('a') as stream:\n"
        "    stream.write(sys.argv[1] + '\\n')\n"
        "subprocess.run(['chitty', 'edit', sys.argv[2], '-s', 'to-plan', '--note',\n"
        "    'Review failed (design): contract missing; planning must choose it.\\n'\n"
        "    '1: fail - missing contract'], check=True)\n"
    )
    result = review_repo.run("run", "--ticket", "TASK-1")
    assert result.stdout == f"TASK-1: {source} → to-plan\n"
    assert log.read_text() == f"{'review' if source == 'review' else 'work'}\n"
    assert review_repo.git("rev-parse", "main") == main_head
    assert (review_repo.worktree / ".git").exists()
    assert (review_repo.worktree / "work.txt").read_text() == "Partial implementation\n"
    review_repo.git("show-ref", "--verify", "refs/heads/task-1")
    assert len(review_repo.git("worktree", "list", "--porcelain").split("worktree ")) - 1 == 2
    repo = Repo.open(review_repo.root)
    stored = repo.find(repo.resolve("1"))
    assert stored.task.frontmatter.status == "to-plan"
    assert stored.task.frontmatter.owner is None
    assert "TASK-1" in review_repo.run("list", "-s", "to-plan").stdout
    review_repo.run("next", exit_code=3)
    with pytest.raises(ChittyError, match="status is to-plan"):
        ticket_action(repo, repo.resolve("1"))
    # The returned ticket remains on its branch and can be planned there.
    os.chdir(review_repo.worktree)
    review_repo.run("edit", "1", "--description", "Contract decided in planning.")
    assert review_repo.git("rev-parse", "main") == main_head


def test_worker_return_stops_without_landing_or_losing_work(review_repo: ReviewMergeRepo):
    """A worker that returns its ticket to `to-plan` stops the run without landing, keeps the branch
    and work, and leaves the ticket to be planned on its branch.
    """
    return_from(review_repo, "doing")


def test_reviewer_return_stops_without_landing_or_losing_work(review_repo: ReviewMergeRepo):
    """A reviewer that returns its ticket to `to-plan` stops the run without landing and keeps the
    branch and work for planning.
    """
    return_from(review_repo, "review")
