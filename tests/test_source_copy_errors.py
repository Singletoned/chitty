from unittest.mock import patch

import pytest

from chitty.errors import ChittyError
from chitty.ids import TaskId
from chitty.store import Repo
from chitty.ticket_source import ticket_source
from tests.conftest import CliRepo
from tests.support import SourceCopy


def check_unaffected(repo):
    assert TaskId.parse("TASK-2") in repo.ticket_ids()
    try:
        copy = repo.source_copy(TaskId.parse("TASK-2"))
    except ChittyError as error:
        pytest.fail(f"unrelated ticket failed: {error}")
    assert copy is not None
    assert copy.task.frontmatter.title == "original"


def check_error(repo, number, *parts):
    with pytest.raises(ChittyError) as raised:
        repo.source_copy(TaskId.parse(f"TASK-{number}"))
    for part in parts:
        assert str(part) in str(raised.value)
    return str(raised.value)


def check_branch_error(repo, *parts):
    check_error(repo, 1, *parts)
    check_unaffected(repo)


def check_malformed_branch(repo):
    message = check_error(repo, 1, "frontmatter is not closed")
    assert message.startswith("task-1:chitty/tasks/TASK-1--")
    check_unaffected(repo)


def check_malformed_working(repo):
    path = repo.root / "chitty/tasks/TASK-3--example.md"
    message = check_error(repo, 3, "frontmatter is not closed")
    assert message.startswith(f"{path}: ")


def test_missing_main_branch_tip(cli: CliRepo, source: SourceCopy):
    source.init_git()
    source.git("branch", "-m", "master")
    source.file(1)
    source.commit()
    source.git("checkout", "-b", "task-2")

    message = "configured main branch `main` has no tip"
    check_error(Repo.open(source.root), 1, message)
    assert message in cli.run("show", "TASK-1", exit_code=1).stderr


def test_diverged(source: SourceCopy):
    source.setup_diverged()
    check_branch_error(Repo.open(source.root), "has diverged refs", "origin/task-1", "task-1")


def test_changed_both(source: SourceCopy):
    source.setup_changed_both()
    source.git("update-ref", "refs/remotes/origin/task-1", source.git("rev-parse", "task-1"))
    source.git("branch", "-D", "task-1")
    check_branch_error(Repo.open(source.root), "changed on both", "origin/task-1", "main")


def test_orphan(source: SourceCopy):
    source.setup_orphan()
    check_branch_error(Repo.open(source.root), "unrelated histories")


def test_malformed_branch(source: SourceCopy):
    source.setup_malformed_branch()
    check_malformed_branch(Repo.open(source.root))


def test_duplicate_working(source: SourceCopy):
    source.setup_base()
    other = source.root / "chitty/tasks/TASK-2--duplicate.md"
    other.write_text(source.file(2).read_text())
    repo = Repo.open(source.root)
    check_error(
        repo,
        2,
        "TASK-2 is used by more than one file:",
        repo.root / "chitty/tasks/TASK-2--example.md",
        repo.root / "chitty/tasks/TASK-2--duplicate.md",
    )


def test_malformed_working(source: SourceCopy):
    source.setup_base()
    path = source.file(3)
    path.write_text(path.read_text().replace("\n---\n", "\n", 1))
    check_malformed_working(Repo.open(source.root))


def test_eager_selection(source: SourceCopy):
    source.setup_diverged()
    repo = Repo.open(source.root)
    original = Repo.source_copy

    def mutant(instance, task_id):
        for other in instance.ticket_ids():
            instance._choose_source(other)
        return original(instance, task_id)

    with (
        patch.object(Repo, "source_copy", mutant),
        pytest.raises((AssertionError, pytest.fail.Exception)),
    ):
        check_unaffected(repo)


def test_swallowed_errors(source: SourceCopy):
    source.setup_malformed_branch()
    repo = Repo.open(source.root)
    original = Repo.source_copy

    def mutant(instance, task_id):
        try:
            return original(instance, task_id)
        except ChittyError:
            return None

    with (
        patch.object(Repo, "source_copy", mutant),
        pytest.raises((AssertionError, pytest.fail.Exception)),
    ):
        check_malformed_branch(repo)
    path = source.file(3)
    path.write_text(path.read_text().replace("\n---\n", "\n", 1))
    with (
        patch.object(Repo, "source_copy", mutant),
        pytest.raises((AssertionError, pytest.fail.Exception)),
    ):
        check_malformed_working(Repo.open(source.root))


def test_ignore_changed_both(source: SourceCopy):
    source.setup_changed_both()
    source.git("update-ref", "refs/remotes/origin/task-1", source.git("rev-parse", "task-1"))
    source.git("branch", "-D", "task-1")
    repo = Repo.open(source.root)
    original = ticket_source

    def mutant(
        task_id, provisional, current, main, tip, local, remote, contains, changed, *, planning
    ):
        return original(
            task_id,
            provisional,
            current,
            main,
            tip,
            local,
            remote,
            contains,
            lambda name: False,
            planning=planning,
        )

    with (
        patch("chitty.store.ticket_source", mutant),
        pytest.raises((AssertionError, pytest.fail.Exception)),
    ):
        check_branch_error(repo, "changed on both", "task-1", "main")
