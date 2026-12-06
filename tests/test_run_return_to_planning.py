import subprocess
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
    code_hash = review_repo.git("rev-parse", "task-1").strip()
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
    assert not review_repo.worktree.exists()
    assert not (review_repo.root / "work.txt").exists()
    assert (
        subprocess.run(
            ["git", "show-ref", "--verify", "--quiet", "refs/heads/task-1"],
            cwd=review_repo.root,
            check=False,
        ).returncode
        == 1
    )
    review_repo.git("cat-file", "-e", code_hash)
    changed = review_repo.git("diff", "--name-only", f"{main_head.strip()}..main").splitlines()
    assert changed == [
        str(
            next((review_repo.root / "chitty/tasks").glob("TASK-1--*.md")).relative_to(
                review_repo.root
            )
        )
    ]
    repo = Repo.open(review_repo.root)
    stored = repo.find(repo.resolve("1"))
    assert stored.task.frontmatter.status == "to-plan"
    assert stored.task.frontmatter.owner is None
    text = stored.path.read_text()
    assert "contract missing" in text
    assert "Earlier work, oldest first" in text
    assert code_hash in text
    assert "TASK-1" in review_repo.run("list", "-s", "to-plan").stdout
    review_repo.run("next", exit_code=3)
    with pytest.raises(ChittyError, match="status is to-plan"):
        ticket_action(repo, repo.resolve("1"))


def test_worker_return_stops_without_landing_or_losing_work(review_repo: ReviewMergeRepo):
    """A worker returns only the ticket to main and preserves code hashes."""
    return_from(review_repo, "doing")


def test_reviewer_return_stops_without_landing_or_losing_work(review_repo: ReviewMergeRepo):
    """A reviewer returns only the ticket to main and preserves code hashes."""
    return_from(review_repo, "review")
