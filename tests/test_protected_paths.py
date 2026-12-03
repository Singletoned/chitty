import pytest

from chitty.errors import ChittyError
from chitty.run import _land
from chitty.store import NextAction, Repo
from tests.conftest import ReviewMergeRepo


def protect(review_repo: ReviewMergeRepo, *paths: str) -> None:
    config = review_repo.root / "chitty.toml"
    config.write_text(
        config.read_text().replace(
            "autocommit = true", f"protected_paths = {list(paths)!r}\nautocommit = true"
        )
    )
    review_repo.git("add", "chitty.toml")
    review_repo.git("commit", "--quiet", "-m", "configure protected paths")


def change_branch_file(review_repo: ReviewMergeRepo, operation: str, path: str) -> None:
    review_repo.git("switch", "--quiet", "task-1")
    target = review_repo.root / path
    if operation == "add":
        target.write_text("branch file\n")
    elif operation == "change":
        target.write_text("changed\n")
    elif operation == "delete":
        target.unlink()
    elif operation == "rename":
        target.rename(target.with_name(target.name + ".renamed"))
    else:
        raise AssertionError(operation)
    review_repo.git("add", "--all")
    review_repo.git("commit", "--quiet", "-m", f"{operation} protected file")
    review_repo.git("switch", "--quiet", "main")


def assert_review_blocked(review_repo: ReviewMergeRepo, path: str) -> None:
    result = review_repo.run("run", "--mode", "review")
    assert not (review_repo.logs / "agent").exists()
    assert result.stdout == "TASK-1: review → doing\n"
    assert (
        f"Review failed (work): the branch changes protected files: `{path}`. "
        "Restore them from `main`." in (review_repo.ticket().section("Notes") or "")
    )


def test_protected_file_is_added(review_repo: ReviewMergeRepo):
    """A ticket branch that adds a protected file goes back to `doing` before any review agent
    starts, so only `main` may create files listed in `protected_paths`.
    """
    protect(review_repo, "new.txt")
    review_repo.branch_for_review()
    change_branch_file(review_repo, "add", "new.txt")
    assert_review_blocked(review_repo, "new.txt")


def test_protected_file_is_changed(review_repo: ReviewMergeRepo):
    """A ticket branch that edits a protected file goes back to `doing` before any review agent
    starts, so files such as the version stay under `main`'s control.
    """
    protect(review_repo, "shared.txt")
    review_repo.branch_for_review()
    change_branch_file(review_repo, "change", "shared.txt")
    assert_review_blocked(review_repo, "shared.txt")


def test_protected_file_is_deleted(review_repo: ReviewMergeRepo):
    """A ticket branch that deletes a protected file goes back to `doing` before review, so a
    branch cannot remove a file only `main` may change.
    """
    protect(review_repo, "shared.txt")
    review_repo.branch_for_review()
    change_branch_file(review_repo, "delete", "shared.txt")
    assert_review_blocked(review_repo, "shared.txt")


def test_protected_file_is_renamed(review_repo: ReviewMergeRepo):
    """A ticket branch that renames a protected file goes back to `doing` before review, so a
    rename cannot slip past the protection.
    """
    protect(review_repo, "shared.txt")
    review_repo.branch_for_review()
    change_branch_file(review_repo, "rename", "shared.txt")
    assert_review_blocked(review_repo, "shared.txt")


def test_similarly_named_unprotected_files_reach_reviewer(review_repo: ReviewMergeRepo):
    """Files that only resemble protected paths, or match them as a glob, still reach review,
    so protection matches exact paths only.
    """
    protect(review_repo, "__init__.py", "a*b.py")
    review_repo.branch_for_review()
    review_repo.git("switch", "--quiet", "task-1")
    (review_repo.root / "__init__.py.bak").write_text("not protected\n")
    (review_repo.root / "ab.py").write_text("literal glob name\n")
    review_repo.git("add", "--all")
    review_repo.git("commit", "--quiet", "-m", "change unprotected neighbors")
    review_repo.git("switch", "--quiet", "main")
    result = review_repo.run("run", "--mode", "review")
    assert result.stdout == "TASK-1: review → done\n"
    assert (review_repo.logs / "agent").exists()


def test_main_change_to_protected_file_merges_and_lands(review_repo: ReviewMergeRepo):
    """A protected file changed on `main` alone does not block review or landing, so only the
    branch's own changes count.
    """
    protect(review_repo, "shared.txt")
    review_repo.branch_for_review()
    review_repo.move_main("main protected update\n")
    result = review_repo.run("run", "--mode", "review")
    assert result.stdout == "TASK-1: review → done\n"
    assert (review_repo.logs / "agent").exists()


def test_absent_protected_paths_reaches_reviewer(review_repo: ReviewMergeRepo):
    """Without `protected_paths` set, review runs as usual, so the feature is opt-in."""
    review_repo.branch_for_review()
    result = review_repo.run("run", "--mode", "review")
    assert result.stdout == "TASK-1: review → done\n"
    assert (review_repo.logs / "agent").exists()


def test_landing_refuses_protected_change_without_moving_main(review_repo: ReviewMergeRepo):
    """Landing refuses a branch that changes a protected file, leaving `main` and the worktree
    as they were, so the guard also holds when review is skipped.
    """
    protect(review_repo, "shared.txt")
    review_repo.branch_for_review()
    review_repo.git("switch", "--quiet", "task-1")
    task = next((review_repo.root / "chitty/tasks").glob("TASK-1--*.md"))
    task.write_text(task.read_text().replace("status: review", "status: done"))
    (review_repo.root / "shared.txt").write_text("protected branch version\n")
    review_repo.git("add", "--all")
    review_repo.git("commit", "--quiet", "-m", "finish with protected change")
    review_repo.git("switch", "--quiet", "main")
    review_repo.git("worktree", "add", "--quiet", str(review_repo.worktree), "task-1")
    before = review_repo.git("rev-parse", "main").strip()
    repo = Repo.open(review_repo.root)
    action = NextAction("review", repo.resolve("1"))
    with pytest.raises(
        ChittyError,
        match="cannot land TASK-1; the branch changes protected files: `shared.txt`",
    ):
        _land(repo, review_repo.worktree, action, "true", "true")
    assert review_repo.git("rev-parse", "main").strip() == before
    assert review_repo.worktree.exists()
