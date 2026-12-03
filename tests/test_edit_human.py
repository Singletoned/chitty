import os
import subprocess
from dataclasses import dataclass, field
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
        edits.run("add", f"Ticket {number}", "-d", "Description.")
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


def test_error_to_done_matrix(edits: HumanRepo, subtests: pytest.Subtests):
    """Only a human with a reason may move an `error` ticket straight to `done`; every other route
    to `done` without review is refused.
    """
    statuses = ("backlog", "planning", "cold-read", "todo", "doing", "blocked", "error")
    number = 4
    for status in statuses:
        for human in (False, True):
            for note in (None, "reason"):
                with subtests.test(status=status, human=human, note=note):
                    task = f"TASK-{number}"
                    number += 1
                    edits.run("add", f"Ticket {task}", "-d", "Description.")
                    edits.run("edit", task, "-s", "todo")
                    args = ["edit", task, "-s", status]
                    if status in ("blocked", "planning"):
                        args += ["--note", "reason"]
                    edits.run(*args)
                    args = ["edit", task, "-s", "done"]
                    if human:
                        args.append("--human")
                    if note:
                        args += ["--note", note]
                    success = status == "error" and human and bool(note)
                    result = edits.run(*args, exit_code=0 if success else 1)
                    if success:
                        content = edits.ticket_path(edits.root, task).read_text()
                        assert "status: done" in content
                        assert "reason" in content
                        assert "human error → done" in content
                    elif status in ("backlog", "planning") and human:
                        assert f"moving {status} → done requires --summary" in result.output
                    elif status == "error" and human:
                        assert (
                            "moving error → done requires --note with the reason" in result.output
                        )
                    else:
                        assert "setting status done requires -s review first" in result.output


def test_human_direct_done_from_planning_statuses(edits: HumanRepo, subtests: pytest.Subtests):
    """A human may close an unstarted ticket as `done` with a non-blank `--summary` given now, for
    work already done elsewhere.
    """
    number = 4
    for status in ("backlog", "to-plan", "planning"):
        for case in ("success", "no human", "no summary", "whitespace", "earlier summary"):
            with subtests.test(status=status, case=case):
                task = f"TASK-{number}"
                number += 1
                edits.run("add", f"Ticket {task}", "-d", "Description.")
                edits.run("edit", task, "-s", status)
                if case == "earlier summary":
                    edits.run("edit", task, "--summary", "Earlier.")
                args = ["edit", task, "-s", "done"]
                if case != "no human":
                    args.append("--human")
                if case in ("success", "no human"):
                    args += ["--summary", "Fixed in abc1234."]
                elif case == "whitespace":
                    args += ["--summary", "   "]
                edits.run(*args, exit_code=0 if case == "success" else 1)
                content = edits.ticket_path(edits.root, task).read_text()
                if case == "success":
                    assert "status: done" in content
                    assert "Fixed in abc1234." in content
                    assert f"human {status} → done" in content
                else:
                    assert f"status: {status}" in content


def test_human_direct_done_for_untestable(edits: HumanRepo, subtests: pytest.Subtests):
    """A human may close a `todo` or `doing` ticket labelled `untestable` with a summary, since no
    review could check it.
    """
    number = 4
    for status in ("todo", "doing"):
        for case in ("success", "no human", "no summary", "no label"):
            with subtests.test(status=status, case=case):
                task = f"TASK-{number}"
                number += 1
                edits.run("add", f"Ticket {task}", "-d", "Description.")
                if case != "no label":
                    edits.run("edit", task, "--add-label", "untestable")
                edits.run("edit", task, "-s", status)
                args = ["edit", task, "-s", "done"]
                if case != "no human":
                    args.append("--human")
                if case != "no summary":
                    args += ["--summary", "Landed in abc1234."]
                edits.run(*args, exit_code=0 if case == "success" else 1)
                content = edits.ticket_path(edits.root, task).read_text()
                if case == "success":
                    assert "status: done" in content
                    assert "Landed in abc1234." in content
                    assert f"human {status} → done" in content
                else:
                    assert f"status: {status}" in content


def test_human_summary_does_not_bypass_review_for_other_statuses(
    edits: HumanRepo, subtests: pytest.Subtests
):
    """`--human --summary` cannot skip review from other statuses, so started work is still
    reviewed.
    """
    for number, status in enumerate(("cold-read", "todo", "doing", "blocked", "dropped"), 4):
        with subtests.test(status=status):
            task = f"TASK-{number}"
            edits.run("add", f"Ticket {task}", "-d", "Description.")
            args = ["edit", task, "-s", status]
            if status == "blocked":
                args += ["--note", "reason"]
            if status == "dropped":
                args += ["--summary", "Not needed."]
            edits.run(*args)
            result = edits.run(
                "edit", task, "-s", "done", "--human", "--summary", "Fixed.", exit_code=1
            )
            assert "setting status done requires -s review first" in result.output
            assert f"status: {status}" in edits.ticket_path(edits.root, task).read_text()


def test_error_to_done_rejects_whitespace_note(edits: HumanRepo):
    """A blank `--note` does not count as the reason for closing an `error` ticket."""
    edits.run("add", "Ticket 4", "-d", "Description.")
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
