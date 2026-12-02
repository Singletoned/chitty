import os
import subprocess
from contextlib import ExitStack
from pathlib import Path

import pytest

from chitty.errors import ChittyError
from chitty.ids import TaskId
from chitty.store import Repo
from tests import support
from tests.conftest import CliRepo


def file(cli: CliRepo, number, title="original"):
    path = cli.root / f"chitty/tasks/TASK-{number}--example.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        f"---\ntitle: {title}\nstatus: todo\ncreated: 2026-01-01\n---\n"
        "\n## Description\n\nFixture.\n"
    )
    return path


def commit_at(cli: CliRepo, date):
    support.git(cli.root, "add", "--all")
    subprocess.run(
        ["git", "commit", "--quiet", "--allow-empty", "-m", "fixture"],
        cwd=cli.root,
        env={**os.environ, "GIT_COMMITTER_DATE": date},
        check=True,
        capture_output=True,
    )


def source_copy(cli: CliRepo, number, repo=None):
    return (repo or Repo.open(cli.root)).source_copy(TaskId.parse(f"TASK-{number}"))


def assert_copy(copy, ref, path, title):
    assert copy is not None
    assert (copy.ref, copy.path, copy.task.frontmatter.title) == (ref, Path(path), title)


def base(cli: CliRepo):
    support.init_git(cli.root)
    file(cli, 1)
    support.commit_all(cli.root)


def branch_edit(cli: CliRepo):
    support.git(cli.root, "checkout", "-b", "task-1")
    file(cli, 1, "branch")
    commit_at(cli, "2020-01-01T00:00:00Z")


def test_provisional_in_linked_worktree(cli: CliRepo, subtests: pytest.Subtests):
    support.init_git(cli.root)
    worktree = cli.root / "linked"
    support.git(cli.root, "worktree", "add", "-b", "task-5", str(worktree))
    previous = Path.cwd()
    try:
        os.chdir(worktree)
        cli.run("add", "provisional fixture", "-d", "Fixture.")
    finally:
        os.chdir(previous)
    path = next((worktree / "chitty/tasks").glob("TASK-*--*.md"))
    task_id = TaskId.parse(path.name.split("--")[0])
    repo = Repo.open(worktree)
    for committed in (False, True):
        with subtests.test(committed=committed):
            copy = repo.source_copy(task_id)
            assert copy is not None
            assert copy.ref is None
            assert copy.path == path.relative_to(worktree)
            assert copy.task.frontmatter.title == "provisional fixture"
            assert copy.task.frontmatter.provisional is True
        if not committed:
            subprocess.run(["git", "add", "--all"], cwd=worktree, check=True)
            subprocess.run(["git", "commit", "-qm", "fixture"], cwd=worktree, check=True)
            repo = Repo.open(worktree)


def test_provisional_is_read_from_the_id(cli: CliRepo):
    support.init_git(cli.root)
    for number in ("K7Q2MA", "K7Q2MC", 4):
        path = file(cli, number)
        path.write_text(path.read_text().replace("status: todo", "provisional: true\nstatus: todo"))
    file(cli, 2)
    support.commit_all(cli.root)
    support.git(cli.root, "checkout", "-b", "feature")
    (cli.root / "chitty/tasks/TASK-K7Q2MA--example.md").unlink()
    (cli.root / "chitty/tasks/TASK-2--example.md").unlink()
    (cli.root / "chitty/tasks/TASK-4--example.md").unlink()
    file(cli, "K7Q2MC", "working")
    assert source_copy(cli, "K7Q2MA") is None
    assert_copy(source_copy(cli, 2), "main", "chitty/tasks/TASK-2--example.md", "original")
    assert_copy(source_copy(cli, "K7Q2MC"), None, "chitty/tasks/TASK-K7Q2MC--example.md", "working")
    assert_copy(source_copy(cli, 4), "main", "chitty/tasks/TASK-4--example.md", "original")


def test_malformed_working_tree_on_planning_branch_is_rejected(cli: CliRepo):
    base(cli)
    support.git(cli.root, "checkout", "-b", "feature")
    path = cli.root / "chitty/tasks/TASK-1--example.md"
    path.write_text(path.read_text().replace("\n---\n", "\n", 1))
    with pytest.raises(ChittyError, match="frontmatter is not closed"):
        source_copy(cli, 1)


def test_malformed_working_tree_does_not_stop_a_branch_copy(cli: CliRepo):
    base(cli)
    support.git(cli.root, "checkout", "-b", "task-1")
    file(cli, 1, "branch")
    support.commit_all(cli.root)
    support.git(cli.root, "checkout", "main")
    (cli.root / "chitty/tasks/TASK-1--example.md").write_text("not frontmatter\n")
    assert_copy(source_copy(cli, 1), "task-1", "chitty/tasks/TASK-1--example.md", "branch")


def test_provisional_on_main_with_its_own_branch_ahead_is_read_from_it(cli: CliRepo):
    support.init_git(cli.root)
    path = file(cli, "K7Q2MY")
    path.write_text(path.read_text().replace("status: todo", "provisional: true\nstatus: todo"))
    support.commit_all(cli.root)
    support.git(cli.root, "checkout", "-b", "task-k7q2my")
    path = file(cli, "K7Q2MY", "branch")
    path.write_text(path.read_text().replace("status: todo", "provisional: true\nstatus: todo"))
    support.commit_all(cli.root)
    support.git(cli.root, "checkout", "main")
    assert_copy(
        source_copy(cli, "K7Q2MY"), "task-k7q2my", "chitty/tasks/TASK-K7Q2MY--example.md", "branch"
    )
    support.git(cli.root, "merge", "--ff-only", "task-k7q2my")
    assert_copy(source_copy(cli, "K7Q2MY"), None, "chitty/tasks/TASK-K7Q2MY--example.md", "branch")


def test_provisional_only_on_its_branch_is_read_from_it(cli: CliRepo):
    support.init_git(cli.root)
    support.git(cli.root, "checkout", "-b", "task-k7q2mx")
    path = file(cli, "K7Q2MX")
    path.write_text(path.read_text().replace("status: todo", "provisional: true\nstatus: todo"))
    support.commit_all(cli.root)
    support.git(cli.root, "checkout", "main")
    assert_copy(
        source_copy(cli, "K7Q2MX"),
        "task-k7q2mx",
        "chitty/tasks/TASK-K7Q2MX--example.md",
        "original",
    )


def test_branch_ahead_despite_later_main_date(cli: CliRepo):
    base(cli)
    branch_edit(cli)
    support.git(cli.root, "checkout", "main")
    file(cli, 2)
    commit_at(cli, "2030-01-01T00:00:00Z")
    assert_copy(source_copy(cli, 1), "task-1", "chitty/tasks/TASK-1--example.md", "branch")


def test_renamed(cli: CliRepo):
    base(cli)
    support.git(cli.root, "checkout", "-b", "task-1")
    file(cli, 1, "renamed").rename(cli.root / "chitty/tasks/TASK-1--renamed.md")
    support.commit_all(cli.root)
    support.git(cli.root, "checkout", "main")
    assert_copy(source_copy(cli, 1), "task-1", "chitty/tasks/TASK-1--renamed.md", "renamed")


def test_remote_only(cli: CliRepo):
    base(cli)
    branch_edit(cli)
    support.git(
        cli.root,
        "update-ref",
        "refs/remotes/origin/task-1",
        support.git(cli.root, "rev-parse", "HEAD"),
    )
    support.git(cli.root, "checkout", "main")
    support.git(cli.root, "branch", "-D", "task-1")
    assert_copy(source_copy(cli, 1), "origin/task-1", "chitty/tasks/TASK-1--example.md", "branch")


def test_remote_ahead_of_local(cli: CliRepo):
    base(cli)
    branch_edit(cli)
    file(cli, 1, "remote")
    support.commit_all(cli.root)
    support.git(
        cli.root,
        "update-ref",
        "refs/remotes/origin/task-1",
        support.git(cli.root, "rev-parse", "HEAD"),
    )
    support.git(cli.root, "reset", "--hard", "HEAD~1")
    support.git(cli.root, "checkout", "main")
    assert_copy(source_copy(cli, 1), "origin/task-1", "chitty/tasks/TASK-1--example.md", "remote")


def test_uncommitted_edit(cli: CliRepo):
    base(cli)
    file(cli, 1, "dirty")
    assert_copy(source_copy(cli, 1), None, "chitty/tasks/TASK-1--example.md", "dirty")


def test_archived(cli: CliRepo):
    base(cli)
    support.git(cli.root, "checkout", "-b", "task-1")
    archive = cli.root / "chitty/tasks/archive/TASK-1--example.md"
    archive.parent.mkdir()
    file(cli, 1, "archived").rename(archive)
    support.commit_all(cli.root)
    support.git(cli.root, "checkout", "main")
    assert_copy(
        source_copy(cli, 1), "task-1", "chitty/tasks/archive/TASK-1--example.md", "archived"
    )


def test_branch_deletes(cli: CliRepo):
    base(cli)
    support.git(cli.root, "checkout", "-b", "task-1")
    file(cli, 1).unlink()
    support.commit_all(cli.root)
    support.git(cli.root, "checkout", "main")
    assert source_copy(cli, 1) is None


def test_merged_then_main_changed(cli: CliRepo):
    base(cli)
    branch_edit(cli)
    support.git(cli.root, "checkout", "main")
    support.git(cli.root, "merge", "--ff-only", "task-1")
    file(cli, 1, "main")
    support.commit_all(cli.root)
    assert_copy(source_copy(cli, 1), None, "chitty/tasks/TASK-1--example.md", "main")


def test_no_further_ref_reads(cli: CliRepo):
    support.init_git(cli.root)
    for number in (1, 2):
        file(cli, number)
    support.commit_all(cli.root)
    for number in (1, 2):
        support.git(cli.root, "checkout", "-b", f"task-{number}", "main")
        file(cli, number, f"branch{number}")
        support.commit_all(cli.root)
    support.git(cli.root, "checkout", "main")
    repo = Repo.open(cli.root)
    repo.ticket_ids()
    with ExitStack() as stack:
        calls = support.wrapped_git(stack)
        for number in (1, 2):
            assert_copy(
                source_copy(cli, number, repo),
                f"task-{number}",
                f"chitty/tasks/TASK-{number}--example.md",
                f"branch{number}",
            )
    assert not any(name in {"files_at", "file_at"} for name, _, _ in calls)


def test_invalidation(cli: CliRepo):
    base(cli)
    branch_edit(cli)
    support.git(cli.root, "checkout", "main")
    repo = Repo.open(cli.root)
    first = source_copy(cli, 1, repo)
    assert first == source_copy(cli, 1, repo)
    support.git(cli.root, "checkout", "task-1")
    file(cli, 1, "new")
    support.commit_all(cli.root)
    support.git(cli.root, "checkout", "main")
    repo._invalidate()
    assert_copy(source_copy(cli, 1, repo), "task-1", "chitty/tasks/TASK-1--example.md", "new")


def test_uncommitted_deletion(cli: CliRepo):
    base(cli)
    file(cli, 1).unlink()
    assert source_copy(cli, 1) is None
