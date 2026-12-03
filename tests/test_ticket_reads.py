import os
import subprocess
from pathlib import Path

import pytest

from chitty.ids import TaskId
from chitty.store import Repo
from tests.conftest import CliRepo


@pytest.fixture
def ticket_reads_setup(cli: CliRepo):
    git(cli, "init", "--quiet")
    git(cli, "config", "user.email", "test@example.com")
    git(cli, "config", "user.name", "Test")
    git(cli, "branch", "-M", "main")
    file(cli, "1", "main")
    file(cli, "2", "second")
    commit(cli, "2030-01-01T00:00:00Z")


def git(cli: CliRepo, *args):
    return subprocess.run(
        ["git", *args], cwd=cli.root, check=True, capture_output=True, text=True
    ).stdout.strip()


def commit(cli: CliRepo, date="2026-01-01T00:00:00Z"):
    git(cli, "add", "--all")
    subprocess.run(
        ["git", "commit", "--quiet", "--allow-empty", "-m", "fixture"],
        cwd=cli.root,
        env={**os.environ, "GIT_COMMITTER_DATE": date},
        check=True,
        capture_output=True,
    )


def file(cli: CliRepo, number, title, name="example"):
    path = cli.root / f"chitty/tasks/TASK-{number}--{name}.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        f"---\ntitle: {title}\nstatus: todo\ncreated: 2026-01-01\n---\n"
        "\n## Description\n\nFixture.\n"
    )
    return path


def branch(cli: CliRepo, name="task-1"):
    git(cli, "checkout", "-b", name)


def main(cli: CliRepo):
    git(cli, "checkout", "main")


@pytest.mark.usefixtures("ticket_reads_setup")
def test_branch_edit(cli: CliRepo):
    """`chitty show` on `main` shows the newer copy from the ticket's branch and names it,
    so work in progress is visible.
    """
    branch(cli)
    file(cli, "1", "branch")
    commit(cli)
    main(cli)
    result = cli.run("show", "TASK-1")
    assert "title: branch" in result.stdout
    assert "branch: task-1" in result.stdout


@pytest.mark.usefixtures("ticket_reads_setup")
def test_branch_retitle(cli: CliRepo):
    """A ticket renamed on its branch shows the branch's file path from `main`."""
    branch(cli)
    file(cli, "1", "branch").rename(cli.root / "chitty/tasks/TASK-1--branch.md")
    commit(cli)
    main(cli)
    assert (
        "TASK-1--branch.md" in cli.run("show", "TASK-1").stdout.split("path: ")[1].splitlines()[0]
    )


@pytest.mark.usefixtures("ticket_reads_setup")
def test_branch_archive(cli: CliRepo):
    """A ticket archived on its branch shows its archive path from `main`."""
    branch(cli)
    path = cli.root / "chitty/tasks/TASK-1--example.md"
    archive = path.parent / "archive"
    archive.mkdir(exist_ok=True)
    path.rename(archive / path.name)
    commit(cli)
    main(cli)
    assert (
        cli.run("show", "TASK-1")
        .stdout.split("path: ")[1]
        .splitlines()[0]
        .endswith("chitty/tasks/archive/TASK-1--example.md")
    )


@pytest.mark.usefixtures("ticket_reads_setup")
def test_unrelated_branch_only(cli: CliRepo):
    """A ticket that exists only on a non-ticket branch is not found, so stray copies are
    ignored.
    """
    branch(cli, "feature")
    file(cli, "3", "feature")
    commit(cli)
    main(cli)
    result = cli.run("show", "TASK-3", exit_code=1)
    assert result.stderr.startswith("Error: no task TASK-3"), result.stderr


@pytest.mark.usefixtures("ticket_reads_setup")
def test_provisional_branch_only(cli: CliRepo):
    """A provisional ticket that exists only on its own branch can be shown from `main`."""
    branch(cli, "task-k7q2mx")
    path = file(cli, "K7Q2MX", "provisional")
    path.write_text(path.read_text().replace("status: todo", "provisional: true\nstatus: todo"))
    commit(cli)
    main(cli)
    result = cli.run("show", "TASK-K7Q2MX")
    assert "title: provisional" in result.stdout
    assert "branch: task-k7q2mx" in result.stdout


@pytest.mark.usefixtures("ticket_reads_setup")
def test_conflict_does_not_prevent_other_reads_or_edit(cli: CliRepo):
    """A ticket changed on both its branch and `main` does not stop reading or editing
    other tickets.
    """
    branch(cli)
    file(cli, "1", "branch")
    commit(cli)
    main(cli)
    file(cli, "1", "changed main")
    commit(cli)
    cli.run("show", "TASK-2")
    cli.run("edit", "TASK-2", "--note", "x")


@pytest.mark.usefixtures("ticket_reads_setup")
def test_ticket_changed_on_branch_and_main_shows_branch_copy(cli: CliRepo):
    """A ticket changed on both its local branch and `main` shows the branch copy."""
    branch(cli)
    file(cli, "1", "branch")
    commit(cli)
    main(cli)
    file(cli, "1", "changed main")
    commit(cli)
    result = cli.run("show", "TASK-1")
    assert "title: branch" in result.output


@pytest.mark.usefixtures("ticket_reads_setup")
def test_malformed_branch_copy(cli: CliRepo):
    """A malformed branch copy fails with a `<branch>:<path>` prefix, so the person can find it."""
    branch(cli)
    path = cli.root / "chitty/tasks/TASK-1--example.md"
    path.write_text("not frontmatter\n")
    commit(cli)
    main(cli)
    result = cli.run("show", "TASK-1", exit_code=1)
    assert (
        "task-1:chitty/tasks/TASK-1--example.md: file must start with '---' frontmatter"
        in result.stderr
    )


@pytest.mark.usefixtures("ticket_reads_setup")
def test_malformed_branch_context(cli: CliRepo):
    """The context of a ticket is known even when its branch copy is malformed."""
    branch(cli)
    path = cli.root / "chitty/tasks/TASK-1--example.md"
    path.write_text("not frontmatter\n")
    commit(cli)
    main(cli)
    assert Repo.open(cli.root).context_of(TaskId.parse("TASK-1")).name == "tasks"


@pytest.mark.usefixtures("ticket_reads_setup")
def test_malformed_main_working_tree_context(cli: CliRepo):
    """The context of a ticket is known even when its working copy on `main` is malformed."""
    branch(cli)
    file(cli, "1", "branch")
    commit(cli)
    main(cli)
    (cli.root / "chitty/tasks/TASK-1--example.md").write_text("not frontmatter\n")
    assert Repo.open(cli.root).context_of(TaskId.parse("TASK-1")).name == "tasks"


@pytest.mark.usefixtures("ticket_reads_setup")
def test_malformed_main_working_tree_find(cli: CliRepo):
    """`find` reads the branch copy when the `main` working copy is malformed, since the
    branch copy is the one in use.
    """
    branch(cli)
    file(cli, "1", "branch")
    commit(cli)
    main(cli)
    (cli.root / "chitty/tasks/TASK-1--example.md").write_text("not frontmatter\n")
    task = Repo.open(cli.root).find(TaskId.parse("TASK-1")).task
    assert task.frontmatter.title == "branch"


@pytest.mark.usefixtures("ticket_reads_setup")
def test_unrelated_linked_worktree_shows_uncommitted_title(cli: CliRepo):
    """In an unrelated linked worktree, `show` uses that worktree's uncommitted edit,
    so people see what they just changed.
    """
    linked = cli.root / "linked"
    git(cli, "worktree", "add", "-b", "feature", str(linked))
    path = linked / "chitty/tasks/TASK-2--example.md"
    path.write_text(path.read_text().replace("title: second", "title: uncommitted"))
    previous = Path.cwd()
    try:
        os.chdir(linked)
        result = cli.run("show", "TASK-2")
    finally:
        os.chdir(previous)
    assert "title: uncommitted" in result.stdout
    assert "title: second" not in result.stdout
