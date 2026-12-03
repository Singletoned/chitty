import subprocess
from pathlib import Path

import pytest

from chitty.errors import ChittyError
from chitty.store import Repo
from tests.conftest import CliRepo


def git(cli: CliRepo, *args: str, cwd: Path | None = None) -> str:
    result = subprocess.run(
        ["git", "-C", str(cwd or cli.root), *args],
        check=True,
        capture_output=True,
        text=True,
    )
    return result.stdout.strip()


def init_git(cli: CliRepo):
    git(cli, "init", "--quiet", "-b", "main")
    git(cli, "config", "user.email", "test@example.com")
    git(cli, "config", "user.name", "Test")
    git(cli, "add", "--all")
    git(cli, "commit", "--quiet", "-m", "setup")


def write_ticket(cli: CliRepo, number: int):
    cli.run("add", f"Seed {number}", "-d", "Description.")
    source = next((cli.root / "chitty/tasks").glob("TASK-*--seed-*.md"))
    target = source.with_name(f"TASK-{number}--seed-{number}.md")
    source.rename(target)
    return target


def test_add_ignores_other_local_and_remote_branches(cli: CliRepo):
    """`chitty add` numbers from the tickets on `main`, ignoring numbers used on other local or
    remote branches, so stray branch tickets do not inflate the sequence.
    """
    for number in range(1, 4):
        cli.run("add", f"Seed {number}", "-d", "Description.")
    init_git(cli)
    source = next((cli.root / "chitty/tasks").glob("TASK-1--seed-1.md"))
    feature_file = source.with_name("TASK-50--feature.md")
    git(cli, "switch", "--quiet", "-c", "feature")
    feature_file.write_text(source.read_text())
    git(cli, "add", "--all")
    git(cli, "commit", "--quiet", "-m", "feature task")
    git(cli, "switch", "--quiet", "main")
    git(cli, "switch", "--quiet", "-c", "temporary")
    remote_file = source.with_name("TASK-60--remote.md")
    remote_file.write_text(source.read_text())
    git(cli, "add", "--all")
    git(cli, "commit", "--quiet", "-m", "remote task")
    remote_commit = git(cli, "rev-parse", "HEAD")
    git(cli, "switch", "--quiet", "main")
    git(cli, "branch", "-D", "temporary")
    git(cli, "update-ref", "refs/remotes/origin/other", remote_commit)
    assert cli.run("add", "Next", "-d", "Description.").stdout.split()[1] == "TASK-4"


def test_add_counts_uncommitted_and_archived_numbers(cli: CliRepo):
    """`chitty add` counts uncommitted and archived tickets in the checkout, so a new ticket never
    reuses a number already on disk.
    """
    cli.run("add", "Seed", "-d", "Description.")
    init_git(cli)
    existing = next((cli.root / "chitty/tasks").glob("TASK-1--seed.md"))
    for number in (7, 9):
        duplicate = existing.with_name(f"TASK-{number}--seed-{number}.md")
        duplicate.write_text(existing.read_text())
    (cli.root / "chitty/tasks/archive").mkdir(parents=True)
    archived = cli.root / "chitty/tasks/TASK-9--seed-9.md"
    archived.rename(cli.root / "chitty/tasks/archive" / archived.name)
    assert cli.run("add", "Next", "-d", "Description.").stdout.split()[1] == "TASK-10"


def test_direct_sequential_allocation_refuses_feature_and_detached_head(cli: CliRepo):
    """Sequential numbers are allocated only on `main`, never on a feature branch or detached
    `HEAD`, so two branches cannot hand out the same number.
    """
    init_git(cli)
    git(cli, "switch", "--quiet", "-c", "feature")
    repo = Repo.open(cli.root)
    with pytest.raises(ChittyError, match="only be allocated on main"):
        repo.next_number(repo.context("tasks"))
    git(cli, "checkout", "--quiet", "--detach")
    repo = Repo.open(cli.root)
    with pytest.raises(ChittyError, match="only be allocated on main"):
        repo.next_number(repo.context("tasks"))


def test_linked_worktree_refuses_sequential_allocation_but_random_works(
    cli: CliRepo, request: pytest.FixtureRequest
):
    """A linked worktree on a branch cannot allocate sequential numbers but can allocate random IDs,
    which cannot collide across branches.
    """
    init_git(cli)
    worktree = cli.tmp / "feature-worktree"
    git(cli, "worktree", "add", "--quiet", "-b", "feature", str(worktree))
    request.addfinalizer(lambda: git(cli, "worktree", "remove", "--force", str(worktree)))
    repo = Repo.open(worktree)
    with pytest.raises(ChittyError, match="only be allocated on main"):
        repo.next_number(repo.context("tasks"))

    config = worktree / "chitty.toml"
    config.write_text(
        config.read_text() + '\n[contexts.random]\nprefix = "RANDOM"\nrandom_ids = true\n'
    )
    repo = Repo.open(worktree)
    assert repo.next_number(repo.context("random")) >= 10_000_000


def test_delete_mode_counts_a_number_deleted_on_another_branch(cli: CliRepo):
    """With `archive = "delete"`, numbering counts a ticket deleted on another branch, so a deleted
    ticket's number is never reused.
    """
    cli.run("add", "Seed", "-d", "Description.")
    init_git(cli)
    source = next((cli.root / "chitty/tasks").glob("TASK-1--seed.md"))
    git(cli, "switch", "--quiet", "-c", "other")
    deleted = source.with_name("TASK-9--deleted.md")
    deleted.write_text(source.read_text())
    git(cli, "add", "--all")
    git(cli, "commit", "--quiet", "-m", "add deleted number")
    deleted.unlink()
    git(cli, "commit", "--quiet", "-am", "delete ticket")
    git(cli, "switch", "--quiet", "main")
    config = cli.root / "chitty.toml"
    config.write_text(
        config.read_text().replace("default_context", 'archive = "delete"\ndefault_context')
    )
    repo = Repo.open(cli.root)
    assert repo.next_number(repo.context("tasks")) == 10
