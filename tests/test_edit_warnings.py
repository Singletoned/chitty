import functools
import operator

import pytest

from chitty import locks, mcp
from chitty.errors import ChittyError
from chitty.ids import TaskId
from chitty.model import parse
from chitty.store import Repo
from tests.conftest import CliRepo, RunnerRepo
from tests.test_mcp import call


class TestEditWarnings:
    def test_checkbox_criterion_text_warns_on_cli(self, cli: CliRepo):
        cli.run("add", "-s", "todo", "Ticket", "-d", "x", "--ac", "One", "--ac", "Two")
        cli.run("edit", "1", "--set-ac", "2", "Reworded", "--check", "2")
        criterion = cli.json("show", "1")["acceptance_criteria"][1]
        assert (criterion["text"], criterion["checked"]) == ("Reworded", True)
        result = cli.run("edit", "1", "--set-ac", "2", "[x] Reworded")
        assert "warning:" in result.output and "--check" in result.output
        assert cli.json("show", "1")["acceptance_criteria"][1]["text"] == "[x] Reworded"
        result = cli.run("add", "-s", "todo", "Other", "-d", "x", "--ac", "[x] Done")
        assert "warning:" in result.output and "--check" in result.output
        assert cli.json("show", "2")["acceptance_criteria"][0]["text"] == "[x] Done"
        result = cli.run("edit", "1", "--ac", " [ ] *extra*")
        assert "warning:" in result.output and "--check" in result.output
        assert "warning:" not in cli.run("edit", "1", "--ac", "[ ] extra", "--json").output
        assert (
            "warning:"
            not in cli.run(
                "add", "-s", "todo", "JSON", "-d", "x", "--ac", "[X] extra", "--json"
            ).output
        )

    def test_checkbox_criterion_text_warns_on_mcp(self, cli: CliRepo):
        added = call("add", status="todo", title="Ticket", description="x", ac=["[x] Done"])
        assert any("--check" in warning for warning in added["warnings"])
        edited = call("edit", id=added["id"], set_ac=[(1, "[x] Done")])
        assert any("--check" in warning for warning in edited["warnings"])


# Fixed examples exercise the status transitions and both front ends.
def test_warnings_on_checked_moves(cli: CliRepo):
    """Moving a ticket with too many criteria to `cold-read` or `todo` warns in the CLI and MCP (but
    not in JSON or on add), so oversized tickets get split.
    """
    criteria = functools.reduce(operator.iadd, (["--ac", f"Criterion {i}"] for i in range(6)), [])
    task = cli.json("add", "Ticket", "-s", "planning", "-d", "Description", *criteria)
    task_id = task["id"]
    for status in ("cold-read", "planning", "todo"):
        result = cli.run("edit", task_id, "-s", status)
        assert ("warning: 6 acceptance criteria" in result.output) == (status != "planning")
    assert (
        "warning: 6 acceptance criteria"
        not in cli.run("add", "Other", "-s", "todo", "-d", "Description", *criteria).output
    )
    cli.run("edit", task_id, "-s", "planning")
    result = call("edit", id=task_id, status="todo")
    assert any("warning: 6 acceptance criteria" in warning for warning in result["warnings"])
    assert "warnings" not in call("edit", id=task_id, status="planning")
    assert "warning:" not in cli.run("edit", task_id, "-s", "todo", "--json").output


def test_missing_dependency_refuses_move_without_changing_file(cli: CliRepo):
    """A move out of `planning` with an unknown dependency is refused and the file is left alone, so
    broken links never reach `todo`.
    """
    task = cli.json("add", "Ticket", "-s", "planning", "-d", "Description")
    from pathlib import Path

    path = Path(task["path"])
    path.write_text(parse(path.read_text()).with_field("depends_on", ["TASK-999999"]).render())
    result = cli.run("edit", task["id"], "-s", "todo", exit_code=1)
    assert "TASK-999999" in result.output
    assert parse(path.read_text()).frontmatter.status == "planning"


def test_run_warning_on_main_before_saving(runner: RunnerRepo, monkeypatch):
    runner.ticket()
    with locks.run_lock(runner.root, "TASK-1", actor="other", mode="work"):
        for index, args in enumerate(
            (
                ("edit", "TASK-1", "--note", "x"),
                ("edit", "TASK-1", "--human", "--note", "human note"),
                ("note", "TASK-1", "another note"),
                ("edit", "TASK-1"),
            )
        ):
            monkeypatch.setenv("CHITTY_ACTOR", f"test-agent-{index}")
            result = runner.run(*args, exit_code=1)
            assert all(s in result.stderr for s in ("TASK-1", "task-1", "other", "work"))
            if len(args) == 2:
                assert result.stderr.index("task-1") < result.stderr.index("nothing to change")
            else:
                assert "--recall" in result.stderr


def test_no_run_warning_for_own_run_or_no_run(runner: RunnerRepo):
    runner.ticket()
    assert "warning:" not in runner.run("note", "TASK-1", "idle").stderr
    with locks.run_lock(runner.root, "TASK-1", actor="test-agent", mode="review"):
        assert "warning:" not in runner.run("note", "TASK-1", "own").stderr


def test_warning_names_worktree_and_pid(runner: RunnerRepo):
    runner.ticket()
    worktree = runner.tmp / "worker"
    runner.git("worktree", "add", "-b", "task-1", str(worktree))
    try:
        with locks.run_lock(runner.root, "TASK-1", actor="other", mode="work"):
            lock = runner.root / ".git/chitty/run/TASK-1.lock"
            lock.write_text('{"pid": 123, "mode": "work"}')
            warning = Repo.open(runner.root).run_warning(TaskId.parse("TASK-1"))
            assert warning is not None
            assert "pid 123" in warning
            assert str(worktree) in warning
    finally:
        runner.git("worktree", "remove", "--force", str(worktree))


def test_run_warning_on_mcp(runner: RunnerRepo, monkeypatch):
    runner.ticket()
    with locks.run_lock(runner.root, "TASK-1", actor="other", mode="review"):
        with pytest.raises(ChittyError, match="--recall"):
            mcp.edit("TASK-1", note="edit")
        monkeypatch.setenv("CHITTY_ACTOR", "another-agent")
        with pytest.raises(ChittyError, match="--recall"):
            mcp.note("TASK-1", "note")


def test_planning_session_edit_on_main(runner: RunnerRepo, monkeypatch):
    runner.ticket()
    monkeypatch.setenv("CHITTY_ACTOR", "other")
    with locks.run_lock(runner.root, "TASK-1", actor="plan-loop", mode="plan"):
        result = runner.run("edit", "TASK-1", "--note", "refused", exit_code=1)
    assert "warning:" in result.stderr
    assert "task-1" not in result.stderr
    assert "planning session" in result.stderr


def test_planning_lock_allows_plan_loop_edit(runner: RunnerRepo, monkeypatch):
    runner.ticket()
    with locks.run_lock(runner.root, "TASK-1", actor="plan-loop", mode="plan"):
        monkeypatch.setenv("CHITTY_ACTOR", "other")
        result = runner.run("edit", "TASK-1", "--note", "refused", exit_code=1)
        assert "planning session" in result.stderr
        monkeypatch.setenv("CHITTY_ACTOR", "plan-loop")
        runner.run("edit", "TASK-1", "--note", "allowed")
