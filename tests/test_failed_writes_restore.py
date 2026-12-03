import subprocess
from dataclasses import dataclass, field
from pathlib import Path

import pytest

from chitty.config import CHITTY_VERSION
from chitty.errors import ChittyError
from chitty.ids import TaskId
from chitty.store import Repo
from tests.conftest import CliRepo


@dataclass
class WritesRepo(CliRepo):
    hook: Path = field(init=False)

    def git(self, *args: str) -> str:
        result = subprocess.run(
            ["git", *args], cwd=self.root, capture_output=True, text=True, check=True
        )
        return result.stdout

    def fail_commits(self):
        self.hook.write_text("#!/bin/sh\nexit 1\n")
        self.hook.chmod(0o755)

    def snapshot(self):
        files = sorted((self.root / "chitty").rglob("*.md"))
        return (
            self.git("status", "--porcelain"),
            {path: path.read_bytes() for path in files},
        )

    def assert_restored(self, before):
        status, files = before
        assert self.git("status", "--porcelain") == status
        assert {
            path: path.read_bytes() for path in sorted((self.root / "chitty").rglob("*.md"))
        } == files

    def assert_command_restores(self, *args: str):
        self.fail_commits()
        before = self.snapshot()
        result = self.run(*args, exit_code=1)
        assert "autocommit failed" in result.output
        self.assert_restored(before)
        self.hook.unlink()
        self.run(*args)


@pytest.fixture
def writes(cli: CliRepo) -> WritesRepo:
    writes = WritesRepo(cli.tmp, cli.root, cli.config_home)
    config = writes.root / "chitty.toml"
    config.write_text(config.read_text().replace("autocommit = false", "autocommit = true"))
    subprocess.run(["git", "init", "--quiet", "-b", "main"], cwd=writes.root, check=True)
    writes.git("config", "user.email", "test@example.com")
    writes.git("config", "user.name", "Test")
    writes.git("add", "chitty.toml")
    writes.git("commit", "--quiet", "-m", "configure")
    writes.run("init")
    writes.git("add", "--all")
    writes.git("commit", "--allow-empty", "--quiet", "-m", "setup")
    assert CHITTY_VERSION in config.read_text()
    writes.hook = writes.root / ".git" / "hooks" / "pre-commit"
    return writes


def test_add_restores_files_and_index_after_autocommit_failure(writes: WritesRepo):
    """A failed autocommit on `add` puts files and index back, so a retry starts clean."""
    writes.fail_commits()
    before = writes.snapshot()

    result = writes.run("add", "First", "-d", "description", exit_code=1)

    assert "autocommit failed" in result.output
    writes.assert_restored(before)
    writes.hook.unlink()
    writes.run("add", "First", "-d", "description")


def test_edit_restores_files_and_index_after_autocommit_failure(writes: WritesRepo):
    """A failed autocommit on `edit` puts files and index back, so no half-saved edit is left
    behind.
    """
    writes.run("add", "First", "-d", "description")
    writes.fail_commits()
    before = writes.snapshot()

    result = writes.run("edit", "1", "--note", "Changed", exit_code=1)

    assert "autocommit failed" in result.output
    writes.assert_restored(before)
    writes.hook.unlink()
    writes.run("edit", "1", "--note", "Changed")


def test_archive_restores_files_and_index_after_autocommit_failure(writes: WritesRepo):
    """A failed autocommit on `archive` of one ticket puts files and index back."""
    writes.run("add", "First", "-d", "description")
    writes.assert_command_restores("archive", "1")


def test_archive_done_restores_files_and_index_after_autocommit_failure(writes: WritesRepo):
    """A failed autocommit on `archive` of all done tickets puts files and index back."""
    writes.run("add", "First", "-d", "description")
    writes.run("edit", "1", "-s", "review")
    writes.run(
        "edit",
        "1",
        "-s",
        "done",
        "--note",
        "Reviewed: ready.",
        "--override-review-independence",
    )
    writes.assert_command_restores("archive")


def test_move_restores_files_and_index_after_autocommit_failure(writes: WritesRepo):
    """A failed autocommit on `move` puts files and index back, so the ticket is not left in two
    contexts.
    """
    writes.run("add", "First", "-d", "description")
    writes.assert_command_restores("move", "1", "human")


def test_renumber_restores_files_and_index_after_autocommit_failure(writes: WritesRepo):
    """A failed autocommit on `renumber` puts files and index back, so references are not left half-
    rewritten.
    """
    writes.run("add", "First", "-d", "description")
    writes.run("add", "Duplicate", "-d", "description")
    original = writes.root / "chitty/tasks/TASK-2--duplicate.md"
    duplicate = writes.root / "chitty/tasks/TASK-1--duplicate.md"
    writes.git("mv", str(original), str(duplicate))
    writes.git("commit", "--quiet", "-m", "duplicate task file")
    writes.assert_command_restores("renumber", str(duplicate))


def test_delete_archive_restores_files_and_index_after_autocommit_failure(writes: WritesRepo):
    """A failed autocommit when archiving by deletion restores the deleted ticket."""
    config = writes.root / "chitty.toml"
    config.write_text(config.read_text().replace('archive = "move"', 'archive = "delete"'))
    writes.git("add", "chitty.toml")
    writes.git("commit", "--quiet", "-m", "enable delete archive")
    writes.run("add", "First", "-d", "description")
    writes.run("edit", "1", "-s", "review")
    writes.run(
        "edit",
        "1",
        "-s",
        "done",
        "--note",
        "Reviewed: ready.",
        "--override-review-independence",
    )
    writes.assert_command_restores("archive", "1")


def test_restore_restores_files_and_index_after_autocommit_failure(writes: WritesRepo):
    """A failed autocommit on `restore` puts files and index back, so the ticket stays archived."""
    writes.run("add", "First", "-d", "description")
    writes.run("archive", "1")
    writes.fail_commits()
    before = writes.snapshot()
    repo = Repo.open(writes.root)

    with pytest.raises(ChittyError, match="autocommit failed"):
        repo.restore(TaskId("TASK", 1))

    writes.assert_restored(before)
    writes.hook.unlink()
    Repo.open(writes.root).restore(TaskId("TASK", 1))
