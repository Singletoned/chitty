import os
import subprocess
from dataclasses import dataclass, field
from itertools import product
from pathlib import Path
from unittest.mock import patch

import pytest

from chitty.ids import TaskId
from chitty.store import Edit, Repo
from tests.conftest import CliRepo


@dataclass
class HumanRepo(CliRepo):
    worktree: Path = field(init=False)

    def git(self, *args: str, cwd: Path | None = None) -> str:
        result = subprocess.run(
            ["git", *args],
            cwd=cwd or self.root,
            capture_output=True,
            text=True,
            check=True,
        )
        return result.stdout

    def ticket_path(self, checkout: Path, task_id: str = "TASK-1") -> Path:
        return next((checkout / "chitty/tasks").glob(f"{task_id}--*.md"))


@pytest.fixture
def edits(cli: CliRepo) -> HumanRepo:
    edits = HumanRepo(cli.tmp, cli.root, cli.config_home)
    edits.git("init", "-q", "-b", "main")
    edits.git("config", "user.email", "test@example.com")
    edits.git("config", "user.name", "Test")
    config = edits.root / "chitty.toml"
    config.write_text(config.read_text().replace("autocommit = false", "autocommit = true"))
    (edits.root / ".gitignore").write_text(".worktrees/\n")
    for number in range(1, 4):
        edits.run("add", "-s", "todo", f"Ticket {number}", "-d", "Description.")
    edits.git("add", "--all")
    edits.git("commit", "-q", "-m", "base")
    edits.worktree = edits.root / ".worktrees/task-1"
    edits.git("worktree", "add", "-q", "-b", "task-1", str(edits.worktree))
    with pytest.MonkeyPatch.context() as worktree_cwd:
        worktree_cwd.chdir(edits.worktree)
        edits.run("edit", "TASK-1", "-s", "doing")
        edits.run("edit", "TASK-1", "-s", "review")
    return edits


def test_repo_human_edit_uses_human_actor(edits: HumanRepo, monkeypatch: pytest.MonkeyPatch):
    """A `human=True` edit records the actor as `human` even inside an agent session, so history
    shows who really made it.
    """
    monkeypatch.delenv("CHITTY_ACTOR")
    monkeypatch.setenv("PI_SESSION_ID", "session-123")
    change = Repo.open(edits.root).edit(TaskId("TASK", 2), Edit(note="direct", human=True))
    assert change.actor == "human"
    assert "human: changed notes" in edits.ticket_path(edits.root, "TASK-2").read_text()


def test_cli_human_edit_preserves_environment_with_session(
    edits: HumanRepo, subtests: pytest.Subtests
):
    """`chitty edit --human` records `human` without changing the caller's environment, so later
    commands keep their actor.
    """
    for override in ("human", None):
        with subtests.test(override=override), patch.dict(os.environ):
            os.environ["PI_SESSION_ID"] = "session-123"
            if override is None:
                os.environ.pop("CHITTY_ACTOR", None)
            else:
                os.environ["CHITTY_ACTOR"] = override
            before = dict(os.environ)
            path = edits.ticket_path(edits.root, "TASK-2")
            previous_count = path.read_text().count("human: changed notes")
            edits.run("edit", "TASK-2", "--note", str(override), "--human")
            assert dict(os.environ) == before
            assert path.read_text().count("human: changed notes") == previous_count + 1


def test_direct_done_cases(edits: HumanRepo, subtests: pytest.Subtests):
    """The CLI passes the current edit and ticket properties to the direct-done rule."""
    cases = (
        ("error", None, ["--human", "--note", "reason"], None),
        ("error", None, ["--human"], "moving error → done requires --note"),
        (
            "error",
            None,
            ["--note", "reason"],
            "setting status done requires -s review first",
        ),
        ("planning", None, ["--human", "--summary", "Fixed."], None),
        (
            "planning",
            None,
            ["--human", "--summary", "   "],
            "moving planning → done requires --summary",
        ),
        ("planning", "Earlier.", ["--human"], "moving planning → done requires --summary"),
        (
            "todo",
            None,
            ["--human", "--summary", "Fixed."],
            "setting status done requires -s review first",
        ),
    )
    for number, (status, earlier, args, refusal) in enumerate(cases, 4):
        with subtests.test(status=status, earlier=earlier, args=args):
            task = f"TASK-{number}"
            edits.run("add", "-s", "todo", f"Ticket {number}", "-d", "Description.")
            edits.run("edit", task, "-s", status)
            if earlier:
                edits.run("edit", task, "--summary", earlier)
            result = edits.run("edit", task, "-s", "done", *args, exit_code=1 if refusal else 0)
            content = edits.ticket_path(edits.root, task).read_text()
            if refusal:
                assert refusal in result.output
                assert f"status: {status}" in content
            else:
                assert "status: done" in content
                assert f"human {status} → done" in content

    edits.run("add", "-s", "todo", "Untestable ticket", "-d", "Description.")
    task = f"TASK-{len(cases) + 4}"
    edits.run("edit", task, "--add-label", "untestable")
    edits.run("edit", task, "-s", "todo")
    result = edits.run("edit", task, "-s", "done", "--human", "--summary", "Fixed.", exit_code=1)
    assert "setting status done requires -s review first" in result.output
    assert "status: todo" in edits.ticket_path(edits.root, task).read_text()

    for number, (status, owner, args) in enumerate(
        product(
            ("todo", "doing"),
            ("human", "test-agent"),
            (
                ("--human", "--summary", "Done."),
                ("--human", "--summary", "Done.", "--owner", "test-agent"),
                ("--summary", "Done."),
                ("--human",),
                ("--human", "--summary", "Done.", "--owner", "human"),
            ),
        ),
        len(cases) + 5,
    ):
        succeeds = owner == "human" and "--human" in args and "--summary" in args
        with subtests.test(status=status, owner=owner, args=args):
            task = f"TASK-{number}"
            edits.run("add", "-s", "todo", "Direct close", "-d", "Description.")
            edits.run("edit", task, "-s", status, "--owner", owner)
            result = edits.run("edit", task, "-s", "done", *args, exit_code=0 if succeeds else 1)
            content = edits.ticket_path(edits.root, task).read_text()
            if succeeds:
                assert "status: done" in content
                assert "Done." in content
                assert f"human {status} → done" in content
            else:
                assert f"status: {status}" in content
                if owner == "human" and args == ("--human",):
                    assert "--summary" in result.output and status in result.output


def test_agent_closes_backlog_ticket_as_done(edits: HumanRepo, subtests: pytest.Subtests):
    cases = (
        ("backlog", [], ["--summary", "Shipped in TASK-1."], None),
        ("backlog", ["--ac", "Existing criterion"], ["--summary", "Shipped."], "criteria"),
        ("backlog", [], ["--summary", "Shipped.", "--ac", "New criterion"], "criteria"),
        ("branch", [], ["--summary", "Shipped."], "branch"),
        ("backlog", [], [], "--summary"),
        ("backlog", [], ["--summary", "   "], "--summary"),
        ("planning", [], ["--summary", "Shipped."], "requires -s review first"),
    )
    for number, (status, add_args, edit_args, refusal) in enumerate(cases, 4):
        with subtests.test(status=status, edit_args=edit_args):
            task = f"TASK-{number}"
            edits.run("add", "-s", "todo", f"Ticket {number}", "-d", "Description.", *add_args)
            edits.run("edit", task, "-s", "backlog" if status == "branch" else status)
            if status == "branch":
                edits.git("branch", task.lower(), "main")
            result = edits.run(
                "edit", task, "-s", "done", *edit_args, exit_code=1 if refusal else 0
            )
            content = edits.ticket_path(edits.root, task).read_text()
            if refusal:
                assert refusal in result.output
                assert f"status: {status if status != 'branch' else 'backlog'}" in content
            else:
                assert "status: done" in content
                assert "Shipped in TASK-1." in content


def test_error_to_done_rejects_whitespace_note(edits: HumanRepo):
    """A blank `--note` does not count as the reason for closing an `error` ticket."""
    edits.run("add", "-s", "todo", "Ticket 4", "-d", "Description.")
    edits.run("edit", "TASK-4", "-s", "error")
    result = edits.run("edit", "TASK-4", "-s", "done", "--human", "--note", "   ", exit_code=1)
    assert "moving error → done requires --note with the reason" in result.output


def test_human_edit_writes_in_the_worktree(edits: HumanRepo):
    """A human edit of a ticket on a branch commits in its worktree, leaving `main` and both
    checkouts clean, so the edit is not lost on landing.
    """
    main = edits.git("rev-parse", "main").strip()
    result = edits.run("edit", "TASK-1", "-s", "done", "--note", "Reviewed: ok", "--human")
    assert ".worktrees/task-1" in result.output
    content = edits.git("show", f"task-1:{edits.ticket_path(edits.root).relative_to(edits.root)}")
    assert "status: done" in content
    assert "human review → done" in content
    assert edits.git("rev-parse", "main").strip() == main
    assert edits.git("status", "--porcelain").strip() == ""
    assert edits.git("status", "--porcelain", cwd=edits.worktree).strip() == ""
    assert os.environ["CHITTY_ACTOR"] == "test-agent"


def test_edit_without_human_still_refuses(edits: HumanRepo):
    """Without `--human`, editing a ticket whose latest copy is on a branch is refused, so agents
    never write a stale copy.
    """
    result = edits.run("edit", "TASK-1", "-s", "done", "--note", "Reviewed: ok", exit_code=1)
    assert "latest committed version is on branch task-1" in result.output


def test_human_edit_without_a_worktree_keeps_the_refusal(edits: HumanRepo):
    """With no worktree for the branch, a human edit is refused with how to switch, and changes no
    refs or environment.
    """
    edits.git("switch", "-q", "-c", "task-3")
    edits.run("edit", "TASK-3", "--note", "x")
    edits.git("switch", "-q", "main")
    before_task = edits.git("rev-parse", "task-3").strip()
    before_main = edits.git("rev-parse", "main").strip()
    result = edits.run("edit", "TASK-3", "--note", "y", "--human", exit_code=1)
    assert "run `git switch task-3` first" in result.output
    assert edits.git("rev-parse", "task-3").strip() == before_task
    assert edits.git("rev-parse", "main").strip() == before_main
    assert os.environ.get("CHITTY_ACTOR") == "test-agent"
    del os.environ["CHITTY_ACTOR"]
    try:
        edits.run("edit", "TASK-3", "--note", "y", "--human", exit_code=1)
        assert "CHITTY_ACTOR" not in os.environ
    finally:
        os.environ["CHITTY_ACTOR"] = "test-agent"


def test_human_edit_of_a_ticket_on_main_uses_main(edits: HumanRepo):
    """A human edit of a ticket that lives on `main` writes on `main`, not in a worktree."""
    result = edits.run("edit", "TASK-2", "--note", "x", "--human")
    assert ".worktrees" not in result.output
    content = edits.ticket_path(edits.root, "TASK-2").read_text()
    assert "human" in content
