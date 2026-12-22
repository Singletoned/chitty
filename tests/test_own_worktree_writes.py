import subprocess
from dataclasses import dataclass
from pathlib import Path

import pytest

from chitty import ids
from chitty.model import parse
from chitty.store import ChittyError, Edit, Repo, StoredTask, branch_change_warning
from tests.conftest import CliRepo


@dataclass
class OwnWorktree:
    """The main checkout with six tickets and a `task-6` worktree beside it."""

    cli: CliRepo
    path: Path
    relative: Path
    worktree: Path

    @property
    def root(self) -> Path:
        return self.cli.root

    @property
    def tmp(self) -> Path:
        return self.cli.tmp


@pytest.fixture
def own(cli: CliRepo) -> OwnWorktree:
    config = cli.root / "chitty.toml"
    config.write_text(config.read_text().replace("autocommit = false", "autocommit = true"))
    git(cli.root, "init", "-b", "main")
    git(cli.root, "config", "user.email", "test@example.com")
    git(cli.root, "config", "user.name", "Test")
    git(cli.root, "add", "--all")
    git(cli.root, "commit", "-m", "config")
    for number in range(1, 7):
        cli.run("add", "-s", "todo", f"Task {number}", "-d", "Description.")
    path = next((cli.root / "chitty/tasks").glob("TASK-6--*.md"))
    worktree = cli.tmp / "task-6"
    git(cli.root, "worktree", "add", "-b", "task-6", str(worktree), "main")
    return OwnWorktree(cli, path, path.relative_to(cli.root), worktree)


def git(cwd, *args):
    return subprocess.run(
        ["git", *args], cwd=cwd, check=True, capture_output=True, text=True
    ).stdout.strip()


def stored(own: OwnWorktree, root, branch):
    path = root / own.relative
    return StoredTask(
        ids.parse_filename(path.name)[0], "tasks", path, False, parse(path.read_text()), branch
    )


def change_main(own: OwnWorktree):
    own.path.write_text(own.path.read_text().replace("Description.", "Main change."))
    git(own.root, "add", str(own.relative))
    git(own.root, "commit", "-m", "main change")


class TestOwnWorktreeWrites:
    def test_repo_edit_keeps_branch_copy_after_main_change(self, own: OwnWorktree):
        change_main(own)
        task_id = ids.TaskId("TASK", 6)
        change = Repo.open(own.worktree).edit(
            task_id,
            Edit(
                status="error", note="Runner error", skip_verdicts=True, skip_current_version=True
            ),
        )
        content = git(own.worktree, "show", f"HEAD:{own.relative}")
        assert "status: error" in content
        assert "Description." in content
        assert "Main change." not in content
        assert branch_change_warning(task_id, "refs/heads/main", "todo") in change.warnings


def test_cli_write_warns_after_main_change(own: OwnWorktree, monkeypatch: pytest.MonkeyPatch):
    """On a ticket's own branch, edits commit to that branch; once `main` also changes the ticket,
    they still do but warn to merge.
    """
    before = git(own.worktree, "rev-parse", "HEAD")
    monkeypatch.chdir(own.worktree)
    result = own.cli.run("edit", "TASK-6", "--note", "x")
    assert "also changed on" not in result.output
    after = git(own.worktree, "rev-parse", "HEAD")
    assert before != after
    assert "x" in (own.worktree / own.relative).read_text()
    git(own.root, "merge", "--ff-only", "task-6")
    change_main(own)
    result = own.cli.run("edit", "TASK-6", "--note", "x")
    assert branch_change_warning(ids.TaskId("TASK", 6), "refs/heads/main", "todo") in result.output
    assert after != git(own.worktree, "rev-parse", "HEAD")
    shown = own.cli.run("show", "TASK-6")
    assert "Description." in shown.output
    assert "Main change." not in shown.output


def test_stale_write_after_branch_retitle_keeps_one_file(
    own: OwnWorktree, monkeypatch: pytest.MonkeyPatch
):
    """A stale write on `main` after the branch renamed the ticket leaves one file under the new
    name, so `chitty check` finds no duplicate ID.
    """
    monkeypatch.chdir(own.worktree)
    own.cli.run("edit", "TASK-6", "--title", "New title here")
    Repo.open(own.root).edit(
        ids.TaskId("TASK", 6),
        Edit(status="error", note="x", skip_verdicts=True, skip_current_version=True),
    )
    assert [path.name for path in (own.root / "chitty/tasks").glob("TASK-6--*.md")] == [
        "TASK-6--new-title-here.md"
    ]
    assert git(own.root, "status", "--porcelain") == ""
    monkeypatch.chdir(own.root)
    assert "used by more than one file" not in own.cli.run("check").output


def test_stale_title_edit_after_branch_retitle_keeps_one_file(
    own: OwnWorktree, monkeypatch: pytest.MonkeyPatch
):
    """A stale title edit on `main` after a branch rename leaves one file under the newest title, so
    no duplicate ticket file is left behind.
    """
    monkeypatch.chdir(own.worktree)
    own.cli.run("edit", "TASK-6", "--title", "New title here")
    Repo.open(own.root).edit(
        ids.TaskId("TASK", 6), Edit(title="Third name", skip_current_version=True)
    )
    assert [path.name for path in (own.root / "chitty/tasks").glob("TASK-6--*.md")] == [
        "TASK-6--third-name.md"
    ]
    assert git(own.root, "status", "--porcelain") == ""


def test_stale_noop_after_branch_retitle_commits_branch_content(
    own: OwnWorktree, monkeypatch: pytest.MonkeyPatch
):
    """An empty stale edit on `main` after a branch rename takes the branch's file and title and
    commits them, leaving a clean checkout.
    """
    monkeypatch.chdir(own.worktree)
    own.cli.run("edit", "TASK-6", "--title", "New title here")
    Repo.open(own.root).edit(ids.TaskId("TASK", 6), Edit(skip_current_version=True))
    path = own.root / "chitty/tasks/TASK-6--new-title-here.md"
    assert [p.name for p in path.parent.glob("TASK-6--*.md")] == [path.name]
    assert parse(path.read_text()).frontmatter.title == "New title here"
    assert git(own.root, "status", "--porcelain") == ""


def test_guard_allows_unchanged_main(own: OwnWorktree):
    """On its own branch, a ticket whose newest copy is on an unchanged `main` may be edited, since
    nothing newer would be overwritten.
    """
    Repo.open(own.worktree)._require_current_version(stored(own, own.worktree, "main"))


def test_guard_refuses_changed_main(own: OwnWorktree):
    """On its own branch, editing a ticket that `main` changed since the split is refused, so the
    branch never overwrites newer work.
    """
    change_main(own)
    with pytest.raises(ChittyError, match="branch main"):
        Repo.open(own.worktree)._require_current_version(stored(own, own.worktree, "main"))


def test_guard_refuses_other_source(own: OwnWorktree):
    """Editing a ticket whose newest copy is on another branch is refused, naming that branch, so
    edits go where the ticket lives.
    """
    git(own.root, "branch", "feature", "main")
    with pytest.raises(ChittyError, match="branch feature"):
        Repo.open(own.worktree)._require_current_version(stored(own, own.worktree, "feature"))


def test_guard_refuses_other_checkout(own: OwnWorktree):
    """A checkout that is not the ticket's own branch refuses to edit a ticket whose newest copy is
    on `main`, so it cannot fork the ticket.
    """
    feature = own.tmp / "feature"
    git(own.root, "worktree", "add", "-b", "feature", str(feature), "main")
    with pytest.raises(ChittyError, match="branch main"):
        Repo.open(feature)._require_current_version(stored(own, feature, "main"))
