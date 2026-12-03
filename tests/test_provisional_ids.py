import os
import re
import subprocess
from functools import partial
from pathlib import Path
from unittest import mock

import pytest

from tests.conftest import CliRepo


@pytest.fixture
def git_repo(cli: CliRepo) -> None:
    git(cli, "init", "--quiet", "-b", "main")
    git(cli, "config", "user.name", "Test")
    git(cli, "config", "user.email", "test@example.com")
    git(cli, "add", "chitty.toml")
    git(cli, "commit", "--quiet", "-m", "init")
    config = (cli.root / "chitty.toml").read_text()
    (cli.root / "chitty.toml").write_text(
        config + '\n[contexts.backlog]\nprefix = "BACKLOG"\nrandom_ids = true\n'
    )


def git(cli: CliRepo, *args: str, cwd: Path | None = None):
    return subprocess.run(
        ["git", *args], cwd=cwd or cli.root, check=True, capture_output=True, text=True
    ).stdout.strip()


@pytest.mark.usefixtures("git_repo")
def test_add_on_main_is_sequential_and_feature_is_provisional(cli: CliRepo):
    """`chitty add` gives sequential IDs on `main` and provisional ones on a feature branch, so
    branches never claim numbers that `main` may hand out too.
    """
    main = cli.json("add", "Main ticket", "-d", "Description.")
    assert main["id"] == "TASK-1"
    assert main["provisional"] is None
    assert "provisional:" not in (cli.root / "chitty/tasks/TASK-1--main-ticket.md").read_text()
    git(cli, "switch", "-c", "feature")
    branch = cli.json("add", "Branch ticket", "-d", "Description.")
    assert re.search(r"^TASK-[A-Z0-9]*[A-Z][A-Z0-9]*$", branch["id"])
    assert branch["provisional"]


@pytest.mark.usefixtures("git_repo")
def test_main_checkout_switched_to_feature_and_detached_head_are_provisional(cli: CliRepo):
    """The main checkout on a feature branch or a detached HEAD also gets provisional IDs, so the
    rule follows the branch, not the directory.
    """
    git(cli, "switch", "-c", "feature")
    switched = cli.json("add", "Switched", "-d", "Description.")
    assert re.search(r"^TASK-[A-Z0-9]*[A-Z][A-Z0-9]*$", switched["id"])
    assert switched["provisional"]
    git(cli, "checkout", "--detach")
    detached = cli.json("add", "Detached", "-d", "Description.")
    assert re.search(r"^TASK-[A-Z0-9]*[A-Z][A-Z0-9]*$", detached["id"])
    assert detached["provisional"]


@pytest.mark.usefixtures("git_repo")
def test_linked_worktree_uses_default_context_with_provisional_id(
    cli: CliRepo, request: pytest.FixtureRequest
):
    """`chitty add` in a linked worktree gives a provisional ID without dirtying it, so worktree
    agents can file tickets safely.
    """
    worktree = cli.tmp / "feature-worktree"
    git(cli, "worktree", "add", "--quiet", "-b", "feature", str(worktree))
    request.addfinalizer(
        partial(
            subprocess.run,
            ["git", "-C", str(cli.root), "worktree", "remove", "--force", str(worktree)],
            check=True,
        )
    )
    git(cli, "config", "user.email", "test@example.com")
    git(cli, "config", "user.name", "Test")
    result = subprocess.run(
        ["git", "-C", str(worktree), "status", "--porcelain"],
        check=True,
        capture_output=True,
        text=True,
    )
    assert result.stdout == ""
    previous = Path.cwd()
    try:
        os.chdir(worktree)
        ticket = cli.json("add", "Linked", "-d", "Description.")
    finally:
        os.chdir(previous)
    assert re.search(r"^TASK-[A-Z0-9]*[A-Z][A-Z0-9]*$", ticket["id"])
    assert ticket["provisional"]


@pytest.mark.usefixtures("git_repo")
def test_outside_git_keeps_sequential_ids(cli: CliRepo):
    """Outside Git, IDs stay sequential, so repositories without branches never see provisional
    IDs.
    """
    outside = cli.tmp / "outside"
    outside.mkdir()
    (outside / "chitty.toml").write_text((cli.root / "chitty.toml").read_text())
    previous = Path.cwd()
    try:
        os.chdir(outside)
        ticket = cli.json("add", "Outside", "-d", "Description.")
    finally:
        os.chdir(previous)
    assert ticket["id"] == "TASK-1"
    assert ticket["provisional"] is None
    assert "provisional:" not in (outside / "chitty/tasks/TASK-1--outside.md").read_text()


@pytest.mark.usefixtures("git_repo")
def test_move_provisional_off_main_then_promote_on_main(
    cli: CliRepo, request: pytest.FixtureRequest
):
    """Moving a provisional ticket off `main` keeps its suffix, and moving it on `main` gives a
    sequential ID, so promotion clears the provisional marker.
    """
    cli.json("add", "Source", "-d", "Description.")
    git(cli, "add", "--all")
    git(cli, "commit", "--quiet", "-m", "source")
    worktree = cli.tmp / "feature-worktree"
    git(cli, "worktree", "add", "--quiet", "-b", "feature", str(worktree))
    request.addfinalizer(
        partial(
            subprocess.run,
            ["git", "-C", str(cli.root), "worktree", "remove", "--force", str(worktree)],
            check=True,
        )
    )
    previous = Path.cwd()
    try:
        os.chdir(worktree)
        with mock.patch("chitty.store._provisional_draw", return_value=0):
            created = cli.json("add", "Branch", "-d", "Description.")
            assert created["id"] == "TASK-AAAAAA"
            moved = cli.json("move", "TASK-AAAAAA", "human")
        assert moved["id"] == "HUMAN-AAAAAA"
        assert moved["provisional"]
        git(cli, "add", "--all", cwd=worktree)
        git(cli, "commit", "--quiet", "-m", "move", cwd=worktree)
    finally:
        os.chdir(previous)
    git(cli, "merge", "--quiet", "feature")
    promoted = cli.json("move", "HUMAN-AAAAAA", "tasks")
    assert promoted["id"] == "TASK-2"
    assert promoted["provisional"] is None


@pytest.mark.usefixtures("git_repo")
def test_renumber_provisional_duplicate_on_main_clears_marker(cli: CliRepo):
    """`chitty renumber` on `main` gives a duplicate a sequential ID and drops `provisional`, so
    renumbered tickets are ordinary tickets.
    """
    git(cli, "switch", "-c", "feature")
    with mock.patch("chitty.store._provisional_draw", return_value=0):
        provisional = cli.json("add", "Provisional", "-d", "Description.")
    assert provisional["provisional"]
    git(cli, "add", "--all")
    git(cli, "commit", "--quiet", "-m", "provisional")
    git(cli, "switch", "main")
    git(cli, "merge", "--quiet", "feature")
    original = cli.root / "chitty/tasks/TASK-AAAAAA--provisional.md"
    duplicate = cli.root / "chitty/tasks/TASK-AAAAAA--duplicate.md"
    duplicate.write_text(original.read_text())
    result = cli.run("renumber", "chitty/tasks/TASK-AAAAAA--duplicate.md")
    assert "TASK-1" in result.stdout
    assert "provisional:" not in (cli.root / "chitty/tasks/TASK-1--duplicate.md").read_text()


@pytest.mark.usefixtures("git_repo")
def test_origin_main_ref_allows_provisional_ids_without_local_main(cli: CliRepo):
    """A clone with only `origin/main` still gets provisional IDs, so single-branch checkouts
    work.
    """
    git(cli, "switch", "-c", "feature")
    git(cli, "update-ref", "refs/remotes/origin/main", "HEAD")
    git(cli, "branch", "-D", "main")
    ticket = cli.json("add", "Single branch", "-d", "Description.")
    assert ticket["provisional"]


@pytest.mark.usefixtures("git_repo")
def test_random_context_stays_numeric_off_main(cli: CliRepo):
    """A `random_ids` context keeps numeric IDs off `main`, since random numbers already avoid
    clashes.
    """
    git(cli, "switch", "-c", "feature")
    config = cli.root / "chitty.toml"
    config.write_text(
        config.read_text().replace('default_context = "tasks"', 'default_context = "backlog"')
    )
    ticket = cli.json("add", "Backlog ticket")
    assert ticket["id"].startswith("BACKLOG-")
    assert ticket["id"].split("-")[1].isdigit()
    assert ticket["provisional"] is None


@pytest.mark.usefixtures("git_repo")
def test_collision_retries_and_exhaustion(cli: CliRepo):
    """A provisional ID already in use is redrawn and repeated clashes fail loudly, so a new
    ticket never overwrites another.
    """
    git(cli, "switch", "-c", "feature")
    with mock.patch("chitty.store._provisional_draw", return_value=0):
        first = cli.json("add", "Existing", "-d", "Description.")
    assert first["id"] == "TASK-AAAAAA"
    with mock.patch("chitty.store._provisional_draw", side_effect=[0] * 6 + [1] * 6):
        second = cli.json("add", "Next", "-d", "Description.")
    assert second["id"] == "TASK-BBBBBB"
    with mock.patch("chitty.store._provisional_draw", return_value=0):
        failed = cli.run("add", "Exhausted", "-d", "Description.", exit_code=1)
    assert "no unused provisional ID" in failed.stderr


@pytest.mark.usefixtures("git_repo")
def test_missing_main_ref_fails_on_master(cli: CliRepo):
    # Deliberately create a master-only repository with no main ref.
    """Without a `main` ref, `chitty add` fails naming `main_branch` and creates nothing, so a
    misconfigured repository is fixed rather than guessed at.
    """
    git(cli, "branch", "-m", "master")
    git(cli, "update-ref", "refs/heads/other/main", "HEAD")
    result = cli.run("add", "No ticket", "-d", "Description.", exit_code=1)
    assert "main" in result.output
    assert "main_branch" in result.output
    assert list((cli.root / "chitty" / "tasks").glob("*.md")) == []
