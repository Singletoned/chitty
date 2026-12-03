import subprocess
from contextlib import ExitStack
from unittest.mock import patch

import pytest

from chitty import store
from chitty.errors import ChittyError
from chitty.ids import TaskId
from chitty.store import Repo
from chitty.ticket_source import WORKING_TREE
from tests import support
from tests.conftest import CliRepo
from tests.test_source_copy import file


def check_copy(root, number, ref, title):
    copy = Repo.open(root).source_copy(TaskId.parse(f"TASK-{number}"))
    assert copy is not None
    assert (copy.ref, copy.task.frontmatter.title) == (ref, title)


def checkout_fixture(cli: CliRepo):
    support.init_git(cli.root)
    file(cli, 5, "main")
    file(cli, 7, "main")
    support.commit_all(cli.root)
    support.git(cli.root, "worktree", "add", ".worktrees/task-5", "-b", "task-5")
    worktree = cli.root / ".worktrees/task-5"
    task5 = worktree / "chitty/tasks/TASK-5--example.md"
    task7 = worktree / "chitty/tasks/TASK-7--example.md"
    task5.write_text(task5.read_text().replace("title: main", "title: branch"))
    subprocess.run(["git", "add", str(task5)], cwd=worktree, check=True)
    subprocess.run(["git", "commit", "--quiet", "-m", "branch"], cwd=worktree, check=True)
    task5.write_text(task5.read_text().replace("title: branch", "title: dirty"))
    task7.write_text(task7.read_text().replace("title: main", "title: dirty"))
    support.git(cli.root, "checkout", "-b", "feature")
    file(cli, 7, "dirty")
    return worktree


def check_task5(worktree):
    check_copy(worktree, 5, None, "dirty")


def check_task7_worktree(worktree):
    check_copy(worktree, 7, "main", "main")


def check_task7_feature(cli: CliRepo):
    check_copy(cli.root, 7, None, "dirty")


def check_outside_git(cli: CliRepo):
    repo = Repo.open(cli.root)
    with ExitStack() as stack:
        calls = support.wrapped_git(stack)
        copy = repo.source_copy(TaskId.parse("TASK-5"))
    assert copy is not None
    assert (copy.ref, copy.task.frontmatter.title) == (None, "dirty")
    assert [name for name, _, _ in calls] == ["is_repository"]


def test_linked_worktree_and_feature(cli: CliRepo):
    """In a ticket's worktree its own ticket is read from the working tree and others from `main`;
    on a planning branch every ticket is read from the working tree.
    """
    worktree = checkout_fixture(cli)
    check_task5(worktree)
    check_task7_worktree(worktree)
    check_task7_feature(cli)


def test_outside_git(cli: CliRepo):
    """Outside Git, tickets are read from files with no Git calls beyond one repository check."""
    file(cli, 5, "dirty")
    check_outside_git(cli)


def test_mutant_always_uses_working_tree(cli: CliRepo):
    """The checkout checks fail if `ticket_source` always picks the working tree, so they really
    test the choice.
    """
    worktree = checkout_fixture(cli)
    real = store.ticket_source

    def mutant(*args, **kwargs):
        real(*args, **kwargs)
        return WORKING_TREE

    with patch("chitty.store.ticket_source", mutant):
        with pytest.raises(AssertionError):
            check_task7_worktree(worktree)
        check_task7_feature(cli)


def test_mutant_ignores_current_branch(cli: CliRepo):
    """The checkout checks fail if `ticket_source` ignores the current branch."""
    worktree = checkout_fixture(cli)
    real = store.ticket_source

    def mutant(task_id, provisional, current_branch, *args, planning):
        return real(task_id, provisional, None, *args, planning=planning)

    with patch("chitty.store.ticket_source", mutant), pytest.raises(AssertionError):
        check_task5(worktree)


def test_mutant_treats_non_git_as_repository(cli: CliRepo):
    """The outside-Git check fails if a plain folder is treated as a repository."""
    file(cli, 5, "dirty")
    with (
        patch("chitty.store.git.is_repository", return_value=True),
        pytest.raises(ChittyError, match="refs/heads/main"),
    ):
        check_outside_git(cli)
