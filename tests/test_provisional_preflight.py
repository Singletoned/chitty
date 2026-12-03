from collections import Counter
from pathlib import Path

import pytest

from chitty.errors import ChittyError
from chitty.ids import TaskId
from chitty.store import Repo
from tests.conftest import RepoDirs
from tests.support import commit_all, git, init_git, ticket_file


def base(repo: RepoDirs):
    config = repo.root / "chitty.toml"
    config.write_text(config.read_text() + "random_ids = true\n")
    init_git(repo.root)
    files = {
        ticket_file(repo.root, "tasks", "TASK-3"),
        ticket_file(repo.root, "tasks", "TASK-BAAAAA", provisional=True),
        ticket_file(repo.root, "tasks/archive", "TASK-AAAAAA", provisional=True),
        ticket_file(repo.root, "human", "HUMAN-AAAAAA", provisional=True),
    }
    ticket_file(repo.root, "other/archive", "TASK-CAAAAA", provisional=True)
    commit_all(repo.root)
    return files


def snapshot(repo: RepoDirs):
    return (
        git(repo.root, "rev-parse", "HEAD"),
        (repo.root / ".git/index").read_bytes(),
        {p: p.read_bytes() for p in (repo.root / "chitty").rglob("*.md")},
    )


def check_plan(repo: RepoDirs, files: set[Path], first: int):
    before = snapshot(repo)
    mapping, writable, _, _ = Repo.open(repo.root)._plan_provisional_renumbering(None)
    assert [(str(old), str(new)) for old, new in mapping.items()] == [
        ("TASK-AAAAAA", f"TASK-{first}"),
        ("TASK-BAAAAA", f"TASK-{first + 1}"),
    ]
    assert Counter(t.path for t in writable) == Counter(files)
    assert snapshot(repo) == before


def test_base(repo: RepoDirs):
    """Provisional tickets, archived ones included, get numbers after the highest used, in sorted
    order, and planning writes nothing, so the plan can be shown before any change.
    """
    check_plan(repo, base(repo), 4)


def test_archive_number(repo: RepoDirs):
    """An archived ticket's number is never handed out again, so renumbering cannot collide with
    history.
    """
    files = base(repo)
    files.add(ticket_file(repo.root, "tasks/archive", "TASK-4"))
    commit_all(repo.root)
    check_plan(repo, files, 5)


def test_unconfigured_number(repo: RepoDirs):
    """A number used in an unconfigured context directory is avoided, so tickets in stray folders
    still reserve their IDs.
    """
    files = base(repo)
    ticket_file(repo.root, "other", "TASK-4")
    commit_all(repo.root)
    check_plan(repo, files, 5)


def test_unconfigured_archive_mention(repo: RepoDirs):
    """A number mentioned in an unconfigured archive is avoided, so old references never point
    at a new ticket.
    """
    files = base(repo)
    ticket_file(repo.root, "other/archive", "TASK-CAAAAA", "Mentions TASK-4.", provisional=True)
    commit_all(repo.root)
    check_plan(repo, files, 5)


def own_branch(repo: RepoDirs, task_id: str, *, on_disk: bool):
    if on_disk:
        ticket_file(repo.root, "tasks", task_id)
        commit_all(repo.root)
    branch = task_id.lower()
    git(repo.root, "switch", "-c", branch)
    ticket_file(repo.root, "tasks", task_id, "Branch version.")
    commit_all(repo.root)
    git(repo.root, "switch", "main")
    assert Repo.open(repo.root).find(TaskId.parse(task_id)).branch == branch


def test_branch_selected_number(repo: RepoDirs):
    """A number owned by a ticket branch is avoided, so renumbering on `main` cannot take a number
    a branch is using.
    """
    files = base(repo)
    own_branch(repo, "TASK-4", on_disk=True)
    check_plan(repo, files, 5)


def test_branch_only_number(repo: RepoDirs):
    """A number used only on a ticket branch is avoided, so a ticket not yet on `main` keeps its
    number.
    """
    files = base(repo)
    own_branch(repo, "TASK-4", on_disk=False)
    check_plan(repo, files, 5)


def test_stale_disk_mention(repo: RepoDirs):
    """A mention in `main`'s stale copy of a branch-owned ticket is still avoided, and that file is
    not rewritten, so the branch copy stays authoritative.
    """
    files = base(repo)
    own_branch(repo, "TASK-3", on_disk=True)
    files.remove(ticket_file(repo.root, "tasks", "TASK-3", "Mentions TASK-4."))
    check_plan(repo, files, 5)


def test_deleted_number(repo: RepoDirs):
    """With `archive = "delete"`, a number from a deleted ticket is never reused, so Git history
    keeps one meaning per ID.
    """
    files = base(repo)
    config = repo.root / "chitty.toml"
    config.write_text('archive = "delete"\n' + config.read_text())
    ticket_file(repo.root, "tasks", "TASK-4")
    commit_all(repo.root)
    git(repo.root, "rm", "chitty/tasks/TASK-4--example.md")
    commit_all(repo.root)
    check_plan(repo, files, 5)


def test_conflict(repo: RepoDirs):
    """A ticket changed on both `main` and its branch fails renumbering planning with nothing
    written, so a conflict is resolved before IDs move.
    """
    base(repo)
    own_branch(repo, "TASK-3", on_disk=True)
    ticket_file(repo.root, "tasks", "TASK-3", "Main version.")
    commit_all(repo.root)
    git(
        repo.root, "update-ref", "refs/remotes/origin/task-3", git(repo.root, "rev-parse", "task-3")
    )
    git(repo.root, "branch", "-D", "task-3")
    store = Repo.open(repo.root)
    pattern = r"TASK-3.*changed on both"
    with pytest.raises(ChittyError, match=pattern):
        store.source_of(TaskId.parse("TASK-3"))
    before = snapshot(repo)
    with pytest.raises(ChittyError, match=pattern):
        store._plan_provisional_renumbering(None)
    assert snapshot(repo) == before


def test_standalone(repo: RepoDirs):
    """Outside Git, planning works with nothing or one provisional ticket and writes nothing, so
    renumbering does not depend on Git.
    """
    assert Repo.open(repo.root)._plan_provisional_renumbering(None) == ({}, (), (), ())
    path = ticket_file(repo.root, "tasks", "TASK-AAAAAA", provisional=True)
    before = path.read_bytes()
    mapping, writable, _, _ = Repo.open(repo.root)._plan_provisional_renumbering(None)
    assert mapping == {TaskId.parse("TASK-AAAAAA"): TaskId.parse("TASK-1")}
    assert [t.path for t in writable] == [path]
    assert path.read_bytes() == before
