import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime
from pathlib import Path
from threading import Barrier

import pytest
from hypothesis import HealthCheck, assume, example, given, settings
from hypothesis import strategies as st

from chitty import locks, mcp, planning, recall
from chitty.errors import ChittyError
from chitty.ids import TaskId
from chitty.markdown import escape_literal_asterisks
from chitty.model import STATUSES, parse
from chitty.run import _return_to_planning
from chitty.store import Repo
from tests import examples
from tests.conftest import CliRepo
from tests.support import git


def setup_ticket(cli: CliRepo) -> None:
    config = cli.root / "chitty.toml"
    config.write_text(config.read_text().replace("autocommit = false", "autocommit = true"))
    git(cli.root, "init", "--quiet", "-b", "main")
    git(cli.root, "config", "user.email", "test@example.com")
    git(cli.root, "config", "user.name", "Test")
    git(cli.root, "add", "--all")
    git(cli.root, "commit", "--quiet", "-m", "setup")
    cli.run("add", "Example", "-d", "Example description")


@settings(max_examples=examples(25), suppress_health_check=[HealthCheck.function_scoped_fixture])
@given(
    status=st.sampled_from([status for status in STATUSES if status not in {"done", "dropped"}]),
    reason=st.text(max_size=100),
)
@example(status="planning", reason="**Bold** and `code`\n\n- café 🐙")
@example(status="backlog", reason="0*")
def test_recall_unheld_ticket(
    cli: CliRepo, monkeypatch: pytest.MonkeyPatch, status: str, reason: str
) -> None:
    base = cli.root / ".git" / "recall-test-base"
    if not base.exists():
        setup_ticket(cli)
        base.write_text(git(cli.root, "rev-parse", "HEAD").strip())
    git(cli.root, "reset", "--hard", base.read_text())
    path = next((cli.root / "chitty/tasks").glob("TASK-1--*.md"))
    task = parse(path.read_text()).with_field("status", status)
    try:
        expected_notes = task.with_stamped_note(
            [escape_literal_asterisks(reason)], datetime.now(UTC), "test-agent"
        ).section("Notes")
    except ChittyError:
        assume(False)
    task = task.with_history(datetime.now(UTC), "previous-planner", "to-plan", "planning")
    path.write_text(task.render())
    git(cli.root, "add", "--all")
    git(cli.root, "commit", "--quiet", "-m", "prepare", "--allow-empty")
    cli.run("edit", "TASK-1", "--recall", "--note", reason)
    data = cli.json("show", "TASK-1")
    assert data["status"] == "planning"
    assert data["owner"] == "test-agent"
    assert expected_notes is not None
    assert data["notes"].split("\n", 1)[1] == expected_notes.split("\n", 1)[1]
    assert recall.read_mark(cli.root, "TASK-1") is None
    cli.run("edit", "TASK-1", "--note", "Allowed")
    monkeypatch.setenv("CHITTY_ACTOR", "previous-planner")
    assert "test-agent" in cli.run("edit", "TASK-1", "--note", "Denied", exit_code=1).output
    monkeypatch.setenv("CHITTY_ACTOR", "test-agent")


def test_recall_held_ticket(cli: CliRepo) -> None:
    setup_ticket(cli)
    with locks.run_lock(cli.root, "TASK-1", actor="worker", mode="work"):
        cli.run("edit", "TASK-1", "--recall", "--note", "Reconsider")
        assert "recalled by test-agent" in cli.run("show", "TASK-1").output
        assert "recalled by test-agent" in cli.run("list").output
        assert (
            "test-agent"
            in cli.run("edit", "TASK-1", "--recall", "--note", "Again", exit_code=1).output
        )
    assert "Reconsider" in (recall.read_mark(cli.root, "TASK-1") or "")


@pytest.mark.parametrize("branch_status", ["doing", "done"])
def test_recall_newer_branch(cli: CliRepo, branch_status: str) -> None:
    setup_ticket(cli)
    worktree = cli.tmp / "worker"
    git(cli.root, "worktree", "add", "-b", "task-1", str(worktree))
    path = next((worktree / "chitty/tasks").glob("TASK-1--*.md"))
    path.write_text(parse(path.read_text()).with_field("status", branch_status).render())
    git(worktree, "add", "--all")
    git(worktree, "commit", "--quiet", "-m", "branch progress")
    cli.run("edit", "TASK-1", "--recall", "--note", "Return branch")
    assert "Return branch" in (recall.read_mark(cli.root, "TASK-1") or "")
    main_path = next((cli.root / "chitty/tasks").glob("TASK-1--*.md"))
    assert parse(main_path.read_text()).frontmatter.status == "todo"


def test_return_to_planning_recovers_after_ticket_copy(
    cli: CliRepo, monkeypatch: pytest.MonkeyPatch
) -> None:
    setup_ticket(cli)
    worktree = cli.tmp / "worker"
    git(cli.root, "worktree", "add", "-b", "task-1", str(worktree))
    (worktree / "feature.txt").write_text("work\n")
    git(worktree, "add", "feature.txt")
    git(worktree, "commit", "--quiet", "-m", "feature")
    repo = Repo.open(cli.root)
    from chitty import git as chitty_git

    remove = chitty_git.remove_worktree
    with monkeypatch.context() as patch:

        def interrupted(root: Path, path: Path) -> None:
            raise RuntimeError("interrupted after copying ticket")

        patch.setattr(chitty_git, "remove_worktree", interrupted)
        with pytest.raises(RuntimeError, match="interrupted"):
            _return_to_planning(repo, worktree, TaskId.parse("TASK-1"))
    _return_to_planning(repo, worktree, TaskId.parse("TASK-1"))
    assert not worktree.exists()
    text = next((cli.root / "chitty/tasks").glob("TASK-1--*.md")).read_text()
    assert text.count("Branch removed on return to planning") == 1
    assert not (cli.root / "feature.txt").exists()
    assert remove is chitty_git.remove_worktree


def test_planning_session_recall(cli: CliRepo) -> None:
    setup_ticket(cli)
    with planning.hold_session_lock(planning.plan_directory(cli.root), "TASK-1"):
        cli.run("edit", "TASK-1", "--recall", "--note", "Planning in progress")
    assert "Planning in progress" in (recall.read_mark(cli.root, "TASK-1") or "")
    assert cli.json("show", "TASK-1")["status"] == "todo"


@pytest.mark.parametrize(
    ("before", "after", "via_mcp"),
    [
        ("doing", "review", False),
        ("review", "done", True),
        ("planning", "to-approve", False),
        ("planning", "todo", False),
    ],
)
def test_recalled_ticket_cannot_move_on(
    cli: CliRepo, before: str, after: mcp.Status, via_mcp: bool
) -> None:
    setup_ticket(cli)
    path = next((cli.root / "chitty/tasks").glob("TASK-1--*.md"))
    path.write_text(parse(path.read_text()).with_field("status", before).render())
    git(cli.root, "add", "--all")
    git(cli.root, "commit", "--quiet", "-m", "prepare")
    recall.write_mark(cli.root, "TASK-1", "Try again", "person", datetime.now(UTC))
    if via_mcp:
        with pytest.raises(ChittyError) as error:
            mcp.edit("TASK-1", status=after, note="Reviewed:")
        message = str(error.value)
    else:
        message = cli.run("edit", "TASK-1", "-s", after, exit_code=1).output
    assert all(
        text in message for text in ("person", "Try again", "work is kept", "commit and stop")
    )
    assert cli.json("show", "TASK-1")["status"] == before
    recall.mark_path(cli.root, "TASK-1").unlink()
    if via_mcp:
        mcp.edit("TASK-1", status=after, note="Reviewed:")
    else:
        cli.run("edit", "TASK-1", "-s", after)
    assert cli.json("show", "TASK-1")["status"] == after


def test_atomic_recall_mark(cli: CliRepo) -> None:
    setup_ticket(cli)
    barrier = Barrier(2)

    def request(actor: str) -> subprocess.CompletedProcess[str]:
        barrier.wait()
        return subprocess.run(
            [
                str(Path(sys.executable).parent / "chitty"),
                "edit",
                "TASK-1",
                "--recall",
                "--note",
                actor,
            ],
            cwd=cli.root,
            env={**os.environ, "CHITTY_ACTOR": actor},
            capture_output=True,
            text=True,
            check=False,
        )

    with (
        locks.run_lock(cli.root, "TASK-1", actor="worker", mode="work"),
        ThreadPoolExecutor(max_workers=2) as executor,
    ):
        results = dict(zip(("first", "second"), executor.map(request, ("first", "second"))))
    winners = [actor for actor, result in results.items() if result.returncode == 0]
    assert len(winners) == 1, results
    winner = winners[0]
    loser = "second" if winner == "first" else "first"
    assert results[loser].returncode == 1
    mark = recall.read_mark(cli.root, "TASK-1") or ""
    assert mark.endswith(f" {winner}\n\n{winner}\n")
    assert mark.strip() in results[loser].stdout + results[loser].stderr


def test_write_mark_refuses_existing_mark(cli: CliRepo) -> None:
    """A second mark fails at the atomic link and keeps the first, whatever the timing.

    `test_atomic_recall_mark` reaches this path only when both writers pass the
    earlier check together, so it covers it only some of the time.
    """
    setup_ticket(cli)
    when = datetime(2026, 1, 1, tzinfo=UTC)
    recall.write_mark(cli.root, "TASK-1", "First", "first", when)
    with pytest.raises(ChittyError, match="already has a pending recall") as error:
        recall.write_mark(cli.root, "TASK-1", "Second", "second", when)
    assert "First" in str(error.value)
    assert recall.read_mark(cli.root, "TASK-1") == "### 2026-01-01T00:00:00Z first\n\nFirst\n"
    assert [p.name for p in recall.mark_path(cli.root, "TASK-1").parent.iterdir()] == ["TASK-1"]


def test_recall_refusals(cli: CliRepo) -> None:
    setup_ticket(cli)
    assert "one note" in cli.run("edit", "TASK-1", "--recall", exit_code=2).output
    assert (
        "one note"
        in cli.run("edit", "TASK-1", "--recall", "--note", "a", "--note", "b", exit_code=2).output
    )
    assert (
        "other options"
        in cli.run("edit", "TASK-1", "--recall", "--note", "a", "--title", "b", exit_code=2).output
    )
    path = next((cli.root / "chitty/tasks").glob("TASK-1--*.md"))
    for status, expected in (("dropped", "dropped"), ("done", "revert")):
        path.write_text(parse(path.read_text()).with_field("status", status).render())
        git(cli.root, "add", "--all")
        git(cli.root, "commit", "--quiet", "-m", status)
        assert (
            expected in cli.run("edit", "TASK-1", "--recall", "--note", "Why", exit_code=1).output
        )
