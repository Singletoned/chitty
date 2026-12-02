import io
import os
import shutil
import subprocess
import sys
from contextlib import redirect_stderr
from pathlib import Path

import pytest

from chitty.errors import ChittyError
from chitty.git import add_task_trailers
from chitty.ids import TaskId
from chitty.run import LandingCheckFailed, _land, _land_pending
from chitty.store import NextAction, Repo
from tests.test_cli import CliTestCase


class LandingTestCase(CliTestCase):
    def setUp(self):
        super().setUp()
        self.git("init", "--quiet", "-b", "main")
        self.git("config", "user.email", "test@example.com")
        self.git("config", "user.name", "Test")
        self.run_cli("add", "Landing", "-d", "Description.")
        config = self.root / "chitty.toml"
        config.write_text(
            config.read_text()
            .replace("autocommit = false", "autocommit = true")
            .replace('check = "true"', 'setup = "true"\ncheck = "true"')
        )
        (self.root / ".gitignore").write_text(".worktrees/\n")
        self.git("add", "--all")
        self.git("commit", "--quiet", "-m", "base")
        self.ticket = "TASK-1"
        self.branch = self.ticket.lower()
        self.git("branch", self.branch)
        self.worktree = self.root / ".worktrees" / self.branch
        self.git("worktree", "add", "--quiet", str(self.worktree), self.branch)
        self.main_repo = Repo.open(self.root)

    def git(self, *args: str, cwd: Path | None = None) -> str:
        result = subprocess.run(
            ["git", *args], cwd=cwd or self.root, capture_output=True, text=True, check=True
        )
        return result.stdout

    def finish_ticket(self):
        task = next((self.worktree / "chitty/tasks").glob("TASK-1--*.md"))
        task.write_text(task.read_text().replace("status: todo", "status: done"))
        self.git("add", str(task), cwd=self.worktree)
        self.git("commit", "--quiet", "-m", "finish", cwd=self.worktree)

    def land(self):
        action = NextAction("review", self.main_repo.resolve(self.ticket))
        return _land(self.main_repo, self.worktree, action, "true", "true")


class TestLanding(LandingTestCase):
    def test_landing_squashes_bookkeeping_commits(self):
        base = self.git("rev-parse", "main").strip()
        task = next((self.worktree / "chitty/tasks").glob("TASK-1--*.md"))
        task.write_text(task.read_text().replace("Description.", "Updated description."))
        self.git("add", str(task), cwd=self.worktree)
        self.git("commit", "--quiet", "-m", "chitty: edit TASK-1", cwd=self.worktree)
        work = self.worktree / "src/work.py"
        work.parent.mkdir()
        work.write_text("work = True\n")
        self.git("add", str(work), cwd=self.worktree)
        self.git("commit", "--quiet", "-m", "work", cwd=self.worktree)
        task.write_text(task.read_text().replace("status: todo", "status: done"))
        self.git("add", str(task), cwd=self.worktree)
        self.git("commit", "--quiet", "-m", "chitty: edit TASK-1", cwd=self.worktree)
        tree = self.git("rev-parse", "HEAD^{tree}", cwd=self.worktree).strip()

        self.land()

        assert self.git("log", "--reverse", "--format=%s", f"{base}..main").splitlines() == [
            "work",
            "chitty: land TASK-1",
        ]
        assert self.git("rev-parse", "main^{tree}").strip() == tree

    def test_landing_adds_trailers_and_preserves_commit_data(self):
        self.run_cli("init")
        self.git("add", "chitty.toml", "AGENTS.md", "CLAUDE.md")
        self.git("commit", "--allow-empty", "--quiet", "-m", "setup")
        self.git("merge", "--quiet", "main", cwd=self.worktree)
        messages = (
            "first subject",
            "second subject\n\nSigned-off-by: A <a@example.com>",
            "third subject\n\nTask: TASK-1",
        )
        before = {}
        for index, message in enumerate(messages):
            path = self.worktree / f"file-{index}"
            path.write_text(f"{index}\n")
            self.git("add", path.name, cwd=self.worktree)
            self.git(
                "-c",
                "user.name=Author",
                "-c",
                "user.email=author@example.com",
                "commit",
                "--quiet",
                "-m",
                message,
                cwd=self.worktree,
            )
            sha = self.git("rev-parse", "HEAD", cwd=self.worktree).strip()
            before[message.splitlines()[0]] = (
                self.git(
                    "show", "-s", "--format=%an%x00%ae%x00%ad", "--date=raw", sha, cwd=self.worktree
                ).strip(),
                self.git("rev-parse", f"{sha}^{{tree}}", cwd=self.worktree).strip(),
            )
        self.finish_ticket()
        result = self.run_cli("run")
        assert "landed TASK-1" in result.stdout
        for subject, (author, tree) in before.items():
            sha = self.git("log", "--format=%H", "--grep", subject, "main").splitlines()[0]
            body = self.git("show", "-s", "--format=%B", sha).rstrip().splitlines()
            last = body
            for index in range(len(body) - 1, -1, -1):
                if not body[index].strip():
                    last = body[index + 1 :]
                    break
            assert last.count("Task: TASK-1") == 1
            assert (
                self.git("show", "-s", "--format=%an%x00%ae%x00%ad", "--date=raw", sha).strip()
                == author
            )
            assert self.git("rev-parse", f"{sha}^{{tree}}").strip() == tree

    def test_add_task_trailers_noop_and_merge_rejection(self):
        (self.worktree / "tracked").write_text("work\n")
        self.git("add", "tracked", cwd=self.worktree)
        self.git("commit", "--quiet", "-m", "work\n\nTask: TASK-1", cwd=self.worktree)
        head = self.git("rev-parse", "HEAD", cwd=self.worktree)
        assert add_task_trailers(self.worktree, "main", self.branch, TaskId.parse("TASK-1")) == 0
        assert self.git("rev-parse", "HEAD", cwd=self.worktree) == head
        tree = self.git("rev-parse", "HEAD^{tree}", cwd=self.worktree).strip()
        base = self.git("rev-parse", "main", cwd=self.worktree).strip()
        merge = self.git(
            "commit-tree", tree, "-p", head.strip(), "-p", base, "-m", "merge", cwd=self.worktree
        ).strip()
        self.git("update-ref", f"refs/heads/{self.branch}", merge, head.strip(), cwd=self.worktree)
        with pytest.raises(ChittyError, match="merge commits"):
            add_task_trailers(self.worktree, "main", self.branch, TaskId.parse("TASK-1"))

    def test_missing_ticket_branch_is_noop_even_when_main_is_dirty(self):
        self.finish_ticket()
        self.git("worktree", "remove", str(self.worktree))
        self.git("branch", "-D", self.branch)
        (self.root / "untracked").write_text("local change")

        self.land()

        assert (self.root / "untracked").exists()

    def test_landing_renumbers_provisional_ticket(self):
        provisional = self.worktree / "chitty/tasks/TASK-ABCDEF--new.md"
        provisional.write_text(
            "---\ntitle: New\nstatus: todo\ncreated: 2026-01-01\n"
            "provisional: true\n---\n\n## Description\n\nSee TASK-ABCDEF.\n"
        )
        self.git("add", str(provisional), cwd=self.worktree)
        self.git("commit", "--quiet", "-m", "add provisional", cwd=self.worktree)
        self.finish_ticket()
        self.land()
        ticket = self.root / "chitty/tasks/TASK-2--new.md"
        assert "moved_from: TASK-ABCDEF" in ticket.read_text()
        assert "See TASK-2." in ticket.read_text()
        assert not list((self.root / "chitty/tasks").glob("TASK-ABCDEF--*"))
        assert "chitty: renumber" in self.git("log", "--format=%s", "main")

    def test_ticket_fast_forwards_main_and_cleans_up(self):
        self.finish_ticket()
        self.land()
        commit = self.git("rev-list", "--parents", "-n", "1", "main").split()
        assert len(commit) == 2
        assert "status: done" in next((self.root / "chitty/tasks").glob("TASK-1--*.md")).read_text()
        assert not self.worktree.exists()
        assert self.git("branch", "--list", self.branch) == ""

    def test_landing_preserves_managed_block_refreshed_on_main(self):
        self.git("worktree", "remove", str(self.worktree))
        self.git("branch", "-D", self.branch)
        self.run_cli("init")
        self.git("add", "AGENTS.md", "CLAUDE.md", "chitty.toml")
        self.git("commit", "--allow-empty", "--quiet", "-m", "install managed guide")
        self.git("branch", self.branch)
        self.git("worktree", "add", "--quiet", str(self.worktree), self.branch)
        agents = self.root / "AGENTS.md"
        agents.write_text(
            agents.read_text().replace(
                "Tasks live in `chitty/`; use the `chitty` CLI or MCP, and do not hand-edit",
                "Tasks live in `tickets/`; use the `chitty` CLI or MCP, and do not hand-edit",
            )
        )
        self.git("add", "AGENTS.md")
        self.git("commit", "--quiet", "-m", "refresh managed guide")
        self.finish_ticket()

        self.land()

        assert "Tasks live in `tickets/`" in agents.read_text()
        assert not self.worktree.exists()

    def test_moved_main_is_merged_into_ticket_branch_before_landing(self):
        self.finish_ticket()
        (self.root / "main-change").write_text("main advanced\n")
        self.git("add", "main-change")
        self.git("commit", "--quiet", "-m", "move main")
        self.land()
        assert (self.root / "main-change").read_text() == "main advanced\n"
        assert not self.worktree.exists()
        assert self.git("branch", "--list", self.branch) == ""

    def test_merge_conflict_keeps_main_unchanged_and_worktree_present(self):
        self.finish_ticket()
        shared = self.worktree / "shared.txt"
        shared.write_text("ticket version\n")
        self.git("add", "shared.txt", cwd=self.worktree)
        self.git("commit", "--quiet", "-m", "ticket shared change", cwd=self.worktree)
        (self.root / "shared.txt").write_text("main version\n")
        self.git("add", "shared.txt")
        self.git("commit", "--quiet", "-m", "main shared change")
        main_head = self.git("rev-parse", "HEAD")
        with pytest.raises(ChittyError, match="conflicts"):
            self.land()
        assert self.git("rev-parse", "HEAD") == main_head
        assert self.worktree.exists()

    def test_dirty_main_checkout_refuses_without_changing_history(self):
        self.finish_ticket()
        (self.root / "untracked").write_text("local change")
        main_head = self.git("rev-parse", "HEAD")
        with pytest.raises(ChittyError, match="working tree is dirty"):
            self.land()
        assert self.git("rev-parse", "HEAD") == main_head
        assert self.worktree.exists()

    def test_wrong_main_branch_refuses_without_changing_history(self):
        self.finish_ticket()
        self.git("switch", "-c", "not-main")
        main_head = self.git("rev-parse", "HEAD")
        with pytest.raises(ChittyError, match="must be on branch main"):
            self.land()
        assert self.git("rev-parse", "HEAD") == main_head
        assert self.worktree.exists()

    def test_dirty_worktree_refuses_without_changing_main(self):
        self.finish_ticket()
        (self.worktree / "untracked").write_text("local change")
        main_head = self.git("rev-parse", "HEAD")
        with pytest.raises(ChittyError, match="worktree has uncommitted changes"):
            self.land()
        assert self.git("rev-parse", "HEAD") == main_head
        assert self.worktree.exists()

    def test_ignored_main_file_does_not_prevent_landing(self):
        self.finish_ticket()
        (self.root / ".gitignore").write_text(".worktrees/\nignored.txt\n")
        self.git("add", ".gitignore")
        self.git("commit", "--quiet", "-m", "ignore file")
        (self.root / "ignored.txt").write_text("keep")
        self.land()
        assert (self.root / "ignored.txt").read_text() == "keep"
        assert not self.worktree.exists()

    def test_pending_tickets_land_in_order_one_per_run(self):
        self.finish_ticket()
        self.run_cli("add", "Second", "-d", "Description.")
        second = self.root / ".worktrees" / "task-2"
        self.git("worktree", "add", "--quiet", "-b", "task-2", str(second))
        task = next((second / "chitty/tasks").glob("TASK-2--*.md"))
        task.write_text(task.read_text().replace("status: todo", "status: done"))
        self.git("add", str(task), cwd=second)
        self.git("commit", "--quiet", "-m", "finish second", cwd=second)

        first = _land_pending(self.main_repo)
        assert first is not None

        assert str(first.action.id) == "TASK-1"
        assert not self.worktree.exists()
        assert second.exists()
        later = _land_pending(Repo.open(self.root))
        assert later is not None
        assert str(later.action.id) == "TASK-2"
        assert not second.exists()

    def test_pending_landing_failure_stops_before_later_ticket(self):
        self.finish_ticket()
        self.run_cli("add", "Second", "-d", "Description.")
        second = self.root / ".worktrees" / "task-2"
        self.git("worktree", "add", "--quiet", "-b", "task-2", str(second))
        task = next((second / "chitty/tasks").glob("TASK-2--*.md"))
        task.write_text(task.read_text().replace("status: todo", "status: done"))
        self.git("add", str(task), cwd=second)
        self.git("commit", "--quiet", "-m", "finish second", cwd=second)
        git_dir = self.git("-C", str(self.worktree), "rev-parse", "--git-dir").strip()
        (self.worktree / git_dir / "rebase-merge").mkdir(parents=True)

        with pytest.raises(ChittyError, match="unfinished"):
            _land_pending(self.main_repo)

        assert second.exists()
        shutil.rmtree(self.worktree / git_dir / "rebase-merge")
        landed = _land_pending(self.main_repo)
        assert landed is not None
        assert str(landed.action.id) == "TASK-1"

    def test_run_lands_pending_before_agent_and_next_run_selects_work(self):
        self.run_cli("add", "Next", "-d", "Description.")
        self.run_cli("init")
        self.git("add", "chitty.toml", "AGENTS.md", "CLAUDE.md")
        self.git("commit", "--allow-empty", "--quiet", "-m", "setup")
        self.git("merge", "--quiet", "main", cwd=self.worktree)
        self.finish_ticket()
        fake = self.tmp / "bin" / "pi"
        fake.parent.mkdir()
        fake.write_text(
            "#!" + sys.executable + "\n"
            "import pathlib, subprocess\n"
            "task = pathlib.Path('chitty/tasks/TASK-2--next.md')\n"
            "task.write_text(task.read_text().replace('status: doing', 'status: blocked'))\n"
            "subprocess.run(['git', 'add', str(task)], check=True)\n"
            "subprocess.run(['git', 'commit', '--quiet', '-m', 'agent'], check=True)\n"
        )
        fake.chmod(fake.stat().st_mode | 0o100)
        previous = os.environ.get("PATH", "")
        os.environ["PATH"] = f"{fake.parent}:{previous}"
        try:
            first = self.run_cli("run")
            assert first.stdout == "landed TASK-1\nTASK-1: done → done\n"
            second = self.run_cli("run")
        finally:
            os.environ["PATH"] = previous
        assert second.stdout == "TASK-2: doing → blocked\n"

    def test_pending_landing_failure_is_completed_by_a_later_run(self):
        self.finish_ticket()
        self.run_cli("init")
        self.git("add", "chitty.toml", "AGENTS.md", "CLAUDE.md")
        self.git("commit", "--allow-empty", "--quiet", "-m", "setup")
        self.git("merge", "--quiet", "main", cwd=self.worktree)
        (self.worktree / "uncommitted").write_text("block landing")

        failed = self.run_cli("run", exit_code=1)
        assert "worktree has uncommitted changes" in failed.stderr
        assert self.worktree.exists()

        (self.worktree / "uncommitted").unlink()
        retried = self.run_cli("run")
        assert "landed TASK-1" in retried.stdout
        assert not self.worktree.exists()

    def test_cleanup_failure_after_main_advances_still_lands(self):
        self.finish_ticket()
        action = NextAction("review", self.main_repo.resolve(self.ticket))
        stderr = io.StringIO()
        with redirect_stderr(stderr):
            landed = _land(self.main_repo, self.worktree, action, "true", "touch stray.txt")
        assert landed
        assert self.git("rev-parse", "main") == self.git("rev-parse", self.branch)
        assert self.worktree.exists()
        assert self.git("branch", "--list", self.branch).strip()
        assert "kept worktree" in stderr.getvalue()
        assert "after landing TASK-1:" in stderr.getvalue()

    def test_failed_worktree_removal_is_retried_after_removal_cause_is_fixed(self):
        self.finish_ticket()
        action = NextAction("review", self.main_repo.resolve(self.ticket))
        assert _land(self.main_repo, self.worktree, action, "true", "touch stray.txt")
        (self.worktree / "stray.txt").unlink()
        result = self.run_cli("run", exit_code=3)
        assert "removed merged branch task-1" in result.stderr
        assert not self.worktree.exists()
        assert not self.git("branch", "--list", self.branch).strip()

    def test_failed_landing_check_keeps_main_unchanged(self):
        self.finish_ticket()
        main_head = self.git("rev-parse", "HEAD")
        action = NextAction("review", self.main_repo.resolve(self.ticket))
        with pytest.raises(LandingCheckFailed, match="landing check exited"):
            _land(self.main_repo, self.worktree, action, "true", "false")
        assert self.git("rev-parse", "HEAD") == main_head
        assert self.worktree.exists()
