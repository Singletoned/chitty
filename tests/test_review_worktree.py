import subprocess
from pathlib import Path
from unittest import mock

import pytest

from chitty.git import rebase_in_progress
from tests.conftest import ReviewMergeRepo
from tests.test_protected_paths import protect


def test_prepares_review(review_repo: ReviewMergeRepo):
    review_repo.branch_for_review()
    review_repo.move_main()
    result = review_repo.run("worktree", "task", "1")
    assert result.stdout == f"{review_repo.worktree}\n"
    review_repo.git("merge-base", "--is-ancestor", "main", "HEAD", cwd=review_repo.worktree)
    head = review_repo.git("rev-parse", "HEAD", cwd=review_repo.worktree)
    assert (review_repo.logs / "setup").read_text() == "merged"
    result = review_repo.run("worktree", "task", "1")
    assert result.stdout == f"{review_repo.worktree}\n"
    assert review_repo.git("rev-parse", "HEAD", cwd=review_repo.worktree) == head


@pytest.mark.parametrize("case", ["untracked", "conflict", "config", "agents", "protected"])
def test_refuses_review(review_repo: ReviewMergeRepo, case: str):
    if case == "protected":
        protect(review_repo, "shared.txt")
    review_repo.branch_for_review(shared="branch\n" if case == "conflict" else None)
    if case == "conflict":
        review_repo.move_main(shared="main\n")
    if case in ("config", "agents", "protected"):
        review_repo.git("switch", "--quiet", "task-1")
        path = {"config": "chitty.toml", "agents": "AGENTS.md", "protected": "shared.txt"}[case]
        target = review_repo.root / path
        text = target.read_text()
        if case == "agents":
            text = text.replace("<!-- chitty:end -->", "changed\n<!-- chitty:end -->")
        else:
            text += "\n# changed\n"
        target.write_text(text)
        review_repo.git("add", path)
        review_repo.git("commit", "--quiet", "-m", "change file")
        review_repo.git("switch", "--quiet", "main")
    review_repo.git("worktree", "add", "--quiet", str(review_repo.worktree), "task-1")
    if case == "untracked":
        (review_repo.worktree / "stray.txt").write_text("untracked")
    before = review_repo.git("rev-parse", "task-1")
    result = review_repo.run("worktree", "task", "1", exit_code=1)
    path = {
        "untracked": "stray.txt",
        "conflict": "shared.txt",
        "config": "chitty.toml",
        "agents": "AGENTS.md",
        "protected": "shared.txt",
    }[case]
    assert result.stdout == ""
    assert "cannot prepare TASK-1 for review" in result.stderr
    assert path in result.stderr
    assert str(review_repo.worktree) in result.stderr
    assert not (review_repo.logs / "setup").exists()
    assert review_repo.ticket().frontmatter.status == "review"
    assert not rebase_in_progress(review_repo.worktree)
    if case in ("untracked", "conflict"):
        assert review_repo.git("rev-parse", "task-1") == before


def test_interrupted_rebase(review_repo: ReviewMergeRepo):
    review_repo.branch_for_review(shared="branch\n")
    review_repo.move_main(shared="main\n")

    def interrupted(root: Path, onto: str) -> list[str]:
        subprocess.run(["git", "rebase", onto], cwd=root, capture_output=True, check=False)
        raise KeyboardInterrupt

    with mock.patch("chitty.git.rebase_onto", side_effect=interrupted):
        result = review_repo.run("worktree", "task", "1", exit_code=130)
    assert "interrupted during rebase" in result.stderr
    assert not rebase_in_progress(review_repo.worktree)
