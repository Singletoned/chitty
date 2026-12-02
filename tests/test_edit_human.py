import os
import subprocess
from pathlib import Path
from unittest.mock import patch

from chitty.ids import TaskId
from chitty.store import Edit, Repo
from tests.test_cli import CliTestCase


class TestHumanEdit(CliTestCase):
    def setUp(self):
        super().setUp()
        self.git("init", "-q", "-b", "main")
        self.git("config", "user.email", "test@example.com")
        self.git("config", "user.name", "Test")
        config = self.root / "chitty.toml"
        config.write_text(config.read_text().replace("autocommit = false", "autocommit = true"))
        (self.root / ".gitignore").write_text(".worktrees/\n")
        for number in range(1, 4):
            self.run_cli("add", f"Ticket {number}", "-d", "Description.")
        self.git("add", "--all")
        self.git("commit", "-q", "-m", "base")
        self.worktree = self.root / ".worktrees/task-1"
        self.git("worktree", "add", "-q", "-b", "task-1", str(self.worktree))
        previous = os.getcwd()
        os.chdir(self.worktree)
        try:
            self.run_cli("edit", "TASK-1", "-s", "doing")
            self.run_cli("edit", "TASK-1", "-s", "review")
        finally:
            os.chdir(previous)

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

    def test_repo_human_edit_uses_human_actor(self):
        os.environ.pop("CHITTY_ACTOR")
        os.environ["PI_SESSION_ID"] = "session-123"
        change = Repo.open(self.root).edit(TaskId("TASK", 2), Edit(note="direct", human=True))
        assert change.actor == "human"
        assert "human: changed notes" in self.ticket_path(self.root, "TASK-2").read_text()

    def test_cli_human_edit_preserves_environment_with_session(self):
        for override in ("human", None):
            with self.subTest(override=override), patch.dict(os.environ):
                os.environ["PI_SESSION_ID"] = "session-123"
                if override is None:
                    os.environ.pop("CHITTY_ACTOR", None)
                else:
                    os.environ["CHITTY_ACTOR"] = override
                before = dict(os.environ)
                path = self.ticket_path(self.root, "TASK-2")
                previous_count = path.read_text().count("human: changed notes")
                self.run_cli("edit", "TASK-2", "--note", str(override), "--human")
                assert dict(os.environ) == before
                assert path.read_text().count("human: changed notes") == previous_count + 1

    def test_error_to_done_matrix(self):
        statuses = ("backlog", "planning", "cold-read", "todo", "doing", "blocked", "error")
        number = 4
        for status in statuses:
            for human in (False, True):
                for note in (None, "reason"):
                    with self.subTest(status=status, human=human, note=note):
                        task = f"TASK-{number}"
                        number += 1
                        self.run_cli("add", f"Ticket {task}", "-d", "Description.")
                        self.run_cli("edit", task, "-s", "todo")
                        args = ["edit", task, "-s", status]
                        if status in ("blocked", "planning"):
                            args += ["--note", "reason"]
                        self.run_cli(*args)
                        args = ["edit", task, "-s", "done"]
                        if human:
                            args.append("--human")
                        if note:
                            args += ["--note", note]
                        success = status == "error" and human and bool(note)
                        result = self.run_cli(*args, exit_code=0 if success else 1)
                        if success:
                            content = self.ticket_path(self.root, task).read_text()
                            assert "status: done" in content
                            assert "reason" in content
                            assert "human error → done" in content
                        elif status in ("backlog", "planning") and human:
                            assert f"moving {status} → done requires --summary" in result.output
                        elif status == "error" and human:
                            assert (
                                "moving error → done requires --note with the reason"
                                in result.output
                            )
                        else:
                            assert "setting status done requires -s review first" in result.output

    def test_human_direct_done_from_planning_statuses(self):
        number = 4
        for status in ("backlog", "to-plan", "planning"):
            for case in ("success", "no human", "no summary", "whitespace", "earlier summary"):
                with self.subTest(status=status, case=case):
                    task = f"TASK-{number}"
                    number += 1
                    self.run_cli("add", f"Ticket {task}", "-d", "Description.")
                    self.run_cli("edit", task, "-s", status)
                    if case == "earlier summary":
                        self.run_cli("edit", task, "--summary", "Earlier.")
                    args = ["edit", task, "-s", "done"]
                    if case != "no human":
                        args.append("--human")
                    if case in ("success", "no human"):
                        args += ["--summary", "Fixed in abc1234."]
                    elif case == "whitespace":
                        args += ["--summary", "   "]
                    self.run_cli(*args, exit_code=0 if case == "success" else 1)
                    content = self.ticket_path(self.root, task).read_text()
                    if case == "success":
                        assert "status: done" in content
                        assert "Fixed in abc1234." in content
                        assert f"human {status} → done" in content
                    else:
                        assert f"status: {status}" in content

    def test_human_direct_done_for_untestable(self):
        number = 4
        for status in ("todo", "doing"):
            for case in ("success", "no human", "no summary", "no label"):
                with self.subTest(status=status, case=case):
                    task = f"TASK-{number}"
                    number += 1
                    self.run_cli("add", f"Ticket {task}", "-d", "Description.")
                    if case != "no label":
                        self.run_cli("edit", task, "--add-label", "untestable")
                    self.run_cli("edit", task, "-s", status)
                    args = ["edit", task, "-s", "done"]
                    if case != "no human":
                        args.append("--human")
                    if case != "no summary":
                        args += ["--summary", "Landed in abc1234."]
                    self.run_cli(*args, exit_code=0 if case == "success" else 1)
                    content = self.ticket_path(self.root, task).read_text()
                    if case == "success":
                        assert "status: done" in content
                        assert "Landed in abc1234." in content
                        assert f"human {status} → done" in content
                    else:
                        assert f"status: {status}" in content

    def test_human_summary_does_not_bypass_review_for_other_statuses(self):
        for number, status in enumerate(("cold-read", "todo", "doing", "blocked", "dropped"), 4):
            with self.subTest(status=status):
                task = f"TASK-{number}"
                self.run_cli("add", f"Ticket {task}", "-d", "Description.")
                args = ["edit", task, "-s", status]
                if status == "blocked":
                    args += ["--note", "reason"]
                if status == "dropped":
                    args += ["--summary", "Not needed."]
                self.run_cli(*args)
                result = self.run_cli(
                    "edit", task, "-s", "done", "--human", "--summary", "Fixed.", exit_code=1
                )
                assert "setting status done requires -s review first" in result.output
                assert f"status: {status}" in self.ticket_path(self.root, task).read_text()

    def test_error_to_done_rejects_whitespace_note(self):
        self.run_cli("add", "Ticket 4", "-d", "Description.")
        self.run_cli("edit", "TASK-4", "-s", "error")
        result = self.run_cli(
            "edit", "TASK-4", "-s", "done", "--human", "--note", "   ", exit_code=1
        )
        assert "moving error → done requires --note with the reason" in result.output

    def test_human_edit_writes_in_the_worktree(self):
        main = self.git("rev-parse", "main").strip()
        result = self.run_cli("edit", "TASK-1", "-s", "done", "--note", "Reviewed: ok", "--human")
        assert ".worktrees/task-1" in result.output
        content = self.git("show", f"task-1:{self.ticket_path(self.root).relative_to(self.root)}")
        assert "status: done" in content
        assert "human review → done" in content
        assert self.git("rev-parse", "main").strip() == main
        assert self.git("status", "--porcelain").strip() == ""
        assert self.git("status", "--porcelain", cwd=self.worktree).strip() == ""
        assert os.environ["CHITTY_ACTOR"] == "test-agent"

    def test_edit_without_human_still_refuses(self):
        result = self.run_cli("edit", "TASK-1", "-s", "done", "--note", "Reviewed: ok", exit_code=1)
        assert "latest committed version is on branch task-1" in result.output

    def test_human_edit_without_a_worktree_keeps_the_refusal(self):
        self.git("switch", "-q", "-c", "task-3")
        self.run_cli("edit", "TASK-3", "--note", "x")
        self.git("switch", "-q", "main")
        before_task = self.git("rev-parse", "task-3").strip()
        before_main = self.git("rev-parse", "main").strip()
        result = self.run_cli("edit", "TASK-3", "--note", "y", "--human", exit_code=1)
        assert "run `git switch task-3` first" in result.output
        assert self.git("rev-parse", "task-3").strip() == before_task
        assert self.git("rev-parse", "main").strip() == before_main
        assert os.environ.get("CHITTY_ACTOR") == "test-agent"
        del os.environ["CHITTY_ACTOR"]
        try:
            self.run_cli("edit", "TASK-3", "--note", "y", "--human", exit_code=1)
            assert "CHITTY_ACTOR" not in os.environ
        finally:
            os.environ["CHITTY_ACTOR"] = "test-agent"

    def test_human_edit_of_a_ticket_on_main_uses_main(self):
        result = self.run_cli("edit", "TASK-2", "--note", "x", "--human")
        assert ".worktrees" not in result.output
        content = self.ticket_path(self.root, "TASK-2").read_text()
        assert "human" in content
