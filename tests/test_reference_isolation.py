import subprocess

import pytest

from tests.conftest import CliRepo


def git(cli: CliRepo, *args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=cli.root, check=True, capture_output=True, text=True
    ).stdout.strip()


@pytest.fixture
def reference_isolation_setup(cli: CliRepo):
    config = cli.root / "chitty.toml"
    config.write_text(config.read_text().replace("autocommit = false", "autocommit = true"))
    git(cli, "init", "--quiet")
    git(cli, "config", "user.email", "test@example.com")
    git(cli, "config", "user.name", "Test")
    git(cli, "branch", "-M", "main")
    cli.run("add", "-s", "todo", "One", "-d", "Describe.")
    git(cli, "add", "--all")
    git(cli, "commit", "--quiet", "-m", "initial")
    git(cli, "checkout", "-b", "task-1")
    cli.run("edit", "TASK-1", "--note", "branch")
    git(cli, "checkout", "main")
    path = cli.root / "chitty/tasks/TASK-1--one.md"
    path.write_text(path.read_text().replace("Describe.", "Main change."))
    git(cli, "add", "--all")
    git(cli, "commit", "--quiet", "-m", "main change")
    cli.run("add", "-s", "todo", "Two", "-d", "Describe.")
    cli.run("add", "-s", "todo", "Three", "-d", "Describe.")
    cli.run("add", "Four", "-d", "TASK-1 and TASK-2", "-s", "planning")


@pytest.mark.usefixtures("reference_isolation_setup")
def test_existing_references_do_not_read_conflict(cli: CliRepo):
    """Editing a ticket, or one that depends on a conflicted ticket, still commits, so one
    conflicted ticket never blocks work on its neighbours.
    """
    cli.run("show", "TASK-2")
    for command in (("edit", "TASK-2", "--note", "x"), ("note", "TASK-2", "y")):
        before = git(cli, "rev-parse", "HEAD")
        cli.run(*command)
        assert before != git(cli, "rev-parse", "HEAD")
    path = cli.root / "chitty/tasks/TASK-3--three.md"
    path.write_text(
        path.read_text().replace("status: todo\n", "status: todo\ndepends_on:\n  - TASK-1\n")
    )
    git(cli, "add", "--all")
    git(cli, "commit", "--quiet", "-m", "references")
    before = git(cli, "rev-parse", "HEAD")
    cli.run("edit", "TASK-3", "--note", "x")
    assert before != git(cli, "rev-parse", "HEAD")


@pytest.mark.usefixtures("reference_isolation_setup")
def test_add_conflicted_dependency(cli: CliRepo):
    """Adding a dependency on a conflicted ticket still succeeds, since only its ID must exist."""
    before = git(cli, "rev-parse", "HEAD")
    cli.run("edit", "TASK-2", "--depends-on", "TASK-1")
    assert before != git(cli, "rev-parse", "HEAD")


@pytest.mark.usefixtures("reference_isolation_setup")
def test_missing_reference(cli: CliRepo):
    """A dependency on a ticket that does not exist is refused, naming the ID, so typos in links
    are caught.
    """
    result = cli.run("edit", "TASK-2", "--depends-on", "TASK-99", exit_code=1)
    assert "no task TASK-99" in result.output


@pytest.mark.usefixtures("reference_isolation_setup")
def test_unreadable_mention(cli: CliRepo):
    """A status change on a ticket that mentions a conflicted ticket succeeds and reports the
    mention as unreadable, so the conflict is visible without blocking the edit.
    """
    git(cli, "update-ref", "refs/remotes/origin/task-1", git(cli, "rev-parse", "task-1"))
    git(cli, "branch", "-D", "task-1")
    result = cli.run("edit", "TASK-4", "-s", "todo")
    assert (
        "TASK-1 unreadable: ticket `TASK-1` changed on both `origin/task-1` and `main`"
        in result.stdout
    )
    assert "TASK-2 todo Two" in result.stdout
    assert "status: todo" in cli.run("show", "TASK-4").stdout


@pytest.mark.usefixtures("reference_isolation_setup")
def test_unconfigured_context_reference(cli: CliRepo):
    """A dependency on a ticket in an unconfigured context directory is accepted, so links to
    stray folders do not fail.
    """
    directory = cli.root / "chitty/other"
    directory.mkdir()
    source = cli.root / "chitty/tasks/TASK-2--two.md"
    (directory / "OTHER-1--two.md").write_text(source.read_text())
    git(cli, "add", "--all")
    git(cli, "commit", "--quiet", "-m", "other task")
    cli.run("edit", "TASK-2", "--depends-on", "OTHER-1")
