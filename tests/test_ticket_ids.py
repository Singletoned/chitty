from collections import Counter
from contextlib import ExitStack

import pytest

from chitty.errors import ChittyError
from chitty.ids import TaskId
from chitty.store import Repo
from tests import support
from tests.conftest import CliRepo


@pytest.fixture
def ticket_ids_setup(cli: CliRepo):
    config = cli.root / "chitty.toml"
    config.write_text(config.read_text().replace("autocommit = false", "autocommit = true"))


def file(cli: CliRepo, number):
    path = cli.root / f"chitty/tasks/TASK-{number}--example.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("not parsed\n")
    return path


def ids(cli: CliRepo):
    return Repo.open(cli.root).ticket_ids()


def expected(*numbers):
    return {TaskId.parse(f"TASK-{number}") for number in numbers}


@pytest.mark.usefixtures("ticket_ids_setup")
def test_locations(cli: CliRepo):
    """Ticket IDs come from `main`, the working tree and each ticket's own branch, local or
    remote, but not from other branches, so stray tickets elsewhere are not counted.
    """
    support.init_git(cli.root)
    file(cli, 1)
    old = file(cli, 6)
    file(cli, 7)
    support.commit_all(cli.root)
    support.git(cli.root, "checkout", "-b", "task-5")
    file(cli, 5)
    file(cli, 9)
    support.commit_all(cli.root)
    support.git(cli.root, "checkout", "main")
    support.git(cli.root, "checkout", "-b", "task-6")
    old.rename(old.with_name("TASK-6--renamed.md"))
    support.commit_all(cli.root)
    support.git(cli.root, "checkout", "main")
    support.git(cli.root, "checkout", "-b", "task-7")
    file(cli, 7).unlink()
    support.commit_all(cli.root)
    support.git(cli.root, "checkout", "main")
    support.git(cli.root, "checkout", "-b", "remote-fixture")
    file(cli, 4)
    support.commit_all(cli.root)
    support.git(
        cli.root,
        "update-ref",
        "refs/remotes/origin/task-4",
        support.git(cli.root, "rev-parse", "HEAD"),
    )
    support.git(cli.root, "checkout", "main")
    support.git(cli.root, "branch", "-D", "remote-fixture")
    support.git(cli.root, "checkout", "-b", "feature")
    file(cli, 8)
    support.commit_all(cli.root)
    support.git(cli.root, "checkout", "main")
    file(cli, 2)
    assert ids(cli) == expected(1, 2, 4, 5, 6, 7)


@pytest.mark.usefixtures("ticket_ids_setup")
def test_invalid_main_file(cli: CliRepo):
    """A bad file on `main` fails with a `main:<path>` prefix, so the person can find it."""
    support.init_git(cli.root)
    path = cli.root / "chitty/tasks/notes.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("notes")
    support.commit_all(cli.root)
    path.unlink()
    with pytest.raises(ChittyError, match=r"main:chitty/tasks/notes\.md: "):
        ids(cli)


@pytest.mark.usefixtures("ticket_ids_setup")
def test_invalid_working_file(cli: CliRepo):
    """A bad working-tree file fails with its path as prefix."""
    path = cli.root / "chitty/tasks/notes.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("notes")
    with pytest.raises(ChittyError) as raised:
        ids(cli)
    assert str(raised.value).startswith(f"{path}: ")


@pytest.mark.usefixtures("ticket_ids_setup")
def test_invalid_other_branch_file_ignored(cli: CliRepo):
    """A bad file on a ticket branch is ignored when listing IDs, so one broken branch
    cannot stop every command.
    """
    support.init_git(cli.root)
    support.git(cli.root, "checkout", "-b", "task-5")
    file(cli, 5)
    (cli.root / "chitty/tasks/notes.md").write_text("notes")
    support.commit_all(cli.root)
    support.git(cli.root, "checkout", "main")
    assert ids(cli) == expected(5)


@pytest.mark.usefixtures("ticket_ids_setup")
def test_missing_main(cli: CliRepo):
    """A configured main branch that does not exist yet still lists working and branch tickets."""
    config = cli.root / "chitty.toml"
    config.write_text(config.read_text().replace('main_branch = "main"', 'main_branch = "trunk"'))
    support.init_git(cli.root)
    support.git(cli.root, "checkout", "-b", "task-5")
    file(cli, 5)
    support.commit_all(cli.root)
    support.git(cli.root, "checkout", "main")
    file(cli, 2)
    assert ids(cli) == expected(2, 5)


@pytest.mark.usefixtures("ticket_ids_setup")
def test_no_git_repository(cli: CliRepo):
    """Outside Git, IDs come from the working tree with a single Git probe, so plain
    directories stay fast.
    """
    file(cli, 1)
    repo = Repo.open(cli.root)
    with ExitStack() as stack:
        calls = support.wrapped_git(stack)
        assert repo.ticket_ids() == expected(1)
    assert [name for name, _, _ in calls] == ["is_repository"]


@pytest.mark.usefixtures("ticket_ids_setup")
def test_ref_reads_once_and_cached(cli: CliRepo):
    """Each ref's tree is read once and blobs in one batch, and repeat calls use the cache,
    so listing stays fast with many branches.
    """
    support.init_git(cli.root)
    for number in (1, 2):
        support.git(cli.root, "checkout", "-b", f"task-{number}", "main")
        file(cli, number)
        support.commit_all(cli.root)
    support.git(cli.root, "checkout", "main")
    repo = Repo.open(cli.root)
    with ExitStack() as stack:
        calls = support.wrapped_git(stack)
        assert repo.ticket_ids() == expected(1, 2)
        assert repo.ticket_ids() == expected(1, 2)
        assert Counter(args[1] for name, args, _ in calls if name == "tree_entries") == Counter(
            support.git(cli.root, "rev-parse", ref) for ref in ("main", "task-1", "task-2")
        )
        assert sum(name == "read_blobs" for name, _, _ in calls) == 1
        assert not any(name == "file_at" for name, _, _ in calls)
