import os
import subprocess

import pytest

from tests.conftest import CliRepo


class ArchiveReferencedTicketsRepo(CliRepo):
    cleanups: list

    def add_cleanup(self, function, *args, **kwargs) -> None:
        self.cleanups.append((function, args, kwargs))

    def set_up(self) -> None:
        config = self.root / "chitty.toml"
        config.write_text(config.read_text().replace("autocommit = false", "autocommit = true"))
        self.git("init", "--quiet", "-b", "main")
        self.git("config", "user.email", "test@example.com")
        self.git("config", "user.name", "Test")
        self.git("add", "chitty.toml")
        self.git("commit", "--quiet", "-m", "configure")
        self.run("init")
        self.git("add", "--all")
        self.git("commit", "--allow-empty", "--quiet", "-m", "initial")

    def git(self, *args: str) -> str:
        return subprocess.run(
            ["git", *args], cwd=self.root, capture_output=True, text=True, check=True
        ).stdout

    def done(self, ticket: str):
        self.run("edit", ticket, "-s", "review")
        self.run(
            "edit",
            ticket,
            "-s",
            "done",
            "--human",
            "--override-review-independence",
            "--note",
            "Reviewed: ok",
        )

    def assert_archived_commit(self):
        assert self.git("status", "--short") == ""
        paths = self.git("ls-files", "chitty/tasks").splitlines()
        assert "chitty/tasks/archive/TASK-1--one.md" in paths
        assert "chitty/tasks/TASK-1--one.md" not in paths
        assert self.git("log", "-1", "--format=%s").startswith("chitty: archive TASK-1")
        assert self.json("show", "TASK-1")["archived"]


@pytest.fixture
def archiving(cli: CliRepo):
    case = ArchiveReferencedTicketsRepo(cli.tmp, cli.root, cli.config_home)
    case.cleanups = []
    case.set_up()
    yield case
    for function, args, kwargs in reversed(case.cleanups):
        function(*args, **kwargs)


def test_archive_ticket_named_as_parent(archiving: ArchiveReferencedTicketsRepo):
    """A done ticket another ticket names as its epic can still be archived in one clean commit, so
    parents don't block archiving.
    """
    archiving.run("add", "-s", "todo", "One", "-d", "Description.")
    archiving.run("add", "-s", "todo", "Two", "-d", "Description.")
    path = archiving.root / "chitty/tasks/TASK-2--two.md"
    path.write_text(path.read_text().replace("status: ", "labels: [epic:TASK-1]\nstatus: ", 1))
    archiving.git("add", str(path))
    archiving.git("commit", "--quiet", "-m", "Add epic label")
    archiving.done("TASK-1")
    archiving.run("archive", "TASK-1")
    archiving.assert_archived_commit()


def test_archive_ticket_named_in_depends_on(
    archiving: ArchiveReferencedTicketsRepo,
):
    """A done ticket another ticket depends on can still be archived in one clean commit, so
    dependencies don't block archiving.
    """
    archiving.run("add", "-s", "todo", "One", "-d", "Description.")
    archiving.run("add", "-s", "todo", "Two", "-d", "Description.", "--depends-on", "TASK-1")
    archiving.done("TASK-1")
    archiving.run("archive", "TASK-1")
    archiving.assert_archived_commit()


def test_archive_all_done_when_one_is_a_parent(
    archiving: ArchiveReferencedTicketsRepo,
):
    """Bulk `archive` archives a done parent and leaves its open child, without leaving the tree
    dirty.
    """
    archiving.run("add", "-s", "todo", "One", "-d", "Description.")
    archiving.run("add", "-s", "todo", "Two", "-d", "Description.")
    path = archiving.root / "chitty/tasks/TASK-2--two.md"
    path.write_text(path.read_text().replace("status: ", "labels: [epic:TASK-1]\nstatus: ", 1))
    archiving.git("add", str(path))
    archiving.git("commit", "--quiet", "-m", "Add epic label")
    archiving.done("TASK-1")
    archiving.run("archive")
    assert archiving.git("status", "--short") == ""
    assert archiving.json("show", "TASK-1")["archived"]
    assert not archiving.json("show", "TASK-2")["archived"]


def test_older_worktree_sees_ticket_archived_on_main(
    archiving: ArchiveReferencedTicketsRepo,
):
    """A worktree branched before an archive still resolves the ticket as archived, so it can depend
    on it without a rebase.
    """
    archiving.run("add", "-s", "todo", "One", "-d", "Description.")
    archiving.run("add", "-s", "todo", "Two", "-d", "Description.")
    archiving.done("TASK-2")
    worktree = archiving.root / ".worktrees/task-1"
    archiving.git("worktree", "add", "--quiet", str(worktree), "-b", "task-1")
    archiving.run("archive", "TASK-2")
    os.chdir(worktree)
    archiving.add_cleanup(os.chdir, archiving.root)
    archiving.run("edit", "TASK-1", "--depends-on", "TASK-2")
    assert archiving.json("show", "TASK-2")["archived"]
