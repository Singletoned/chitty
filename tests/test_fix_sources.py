import os
import subprocess

from tests.test_cli import CliTestCase


class TestFixSources(CliTestCase):
    def git(self, *args):
        return subprocess.run(
            ["git", *args], cwd=self.root, check=True, text=True, capture_output=True
        ).stdout.strip()

    def setUp(self):
        super().setUp()
        self.git("init", "-b", "main")
        self.git("config", "user.name", "Test")
        self.git("config", "user.email", "test@example.com")
        self.ticket("3", "dependency", False)

    def ticket(self, number, title, defect=True):
        path = self.root / "chitty" / "tasks" / f"TASK-{number}--{title}.md"
        path.parent.mkdir(parents=True, exist_ok=True)
        dep = "depends_on: [task-3]\n" if defect else ""
        path.write_text(
            f"---\ntitle: {title}\nstatus: backlog\n{dep}created: 2026-01-01\n---\n"
            "\n## Description\n\nFixture.\n"
        )
        return path

    def commit(self):
        self.git("add", ".")
        self.git("commit", "-m", "fixture")

    def test_planning_edit_repairs_and_commits_draft(self):
        config = self.root / "chitty.toml"
        config.write_text(config.read_text().replace("autocommit = false", "autocommit = true"))
        task = self.ticket("5", "own")
        self.commit()
        self.git("checkout", "-b", "plan/x")

        self.run_cli("edit", "TASK-5", "--note", "x")

        committed = self.git("show", f"HEAD:{task.relative_to(self.root)}")
        assert "  - TASK-3" in committed
        assert "x" in committed

    def test_main_copy_with_branch_ahead_on_other_file(self):
        task = self.ticket("5", "own")
        other = self.ticket("6", "other")
        self.commit()
        self.git("checkout", "-b", "task-5")
        (self.root / "unrelated").write_text("changed\n")
        self.commit()
        self.git("checkout", "main")
        before = task.read_bytes()
        head = self.git("rev-parse", "HEAD")
        result = self.run_cli("fix", exit_code=1)
        assert "skipped: read from task-5" in result.output
        assert task.read_bytes() == before
        assert "TASK-3" in other.read_text()
        assert self.git("rev-parse", "HEAD") == head

    def test_main_branch_and_renamed_file(self):
        old = self.ticket("5", "old")
        other = self.ticket("6", "other")
        self.commit()
        self.git("checkout", "-b", "task-5")
        self.git("mv", str(old), str(old.with_name("TASK-5--new.md")))
        self.commit()
        self.git("checkout", "main")
        before = old.read_bytes()
        head = self.git("rev-parse", "HEAD")
        filtered = self.run_cli("fix", str(other))
        assert "TASK-5" not in filtered.output
        result = self.run_cli("fix", exit_code=1)
        assert "skipped: read from task-5" in result.output
        assert old.read_bytes() == before
        assert "TASK-3" in other.read_text()
        assert self.git("rev-parse", "HEAD") == head

    def test_duplicate_files_and_filter(self):
        a = self.ticket("6", "a")
        b = self.ticket("6", "b")
        self.commit()
        before = (a.read_bytes(), b.read_bytes())
        result = self.run_cli("fix", exit_code=1)
        for path in (a, b):
            assert (
                f"{path}: warning: skipped: TASK-6 is used by more than one file" in result.output
            )
        assert (a.read_bytes(), b.read_bytes()) == before
        result = self.run_cli("fix", str(a), exit_code=1)
        assert "skipped: TASK-6 is used by more than one file" in result.output
        assert f"{b}: warning: skipped" not in result.output
        assert (a.read_bytes(), b.read_bytes()) == before
        assert "used by more than one file" in self.run_cli("check", exit_code=1).output

    def test_worktree_sources_and_malformed(self):
        own = self.ticket("5", "own", False)
        self.ticket("6", "other", False)
        self.commit()
        self.git("branch", "task-5")
        worktree = self.tmp / "task-5"
        self.git("worktree", "add", str(worktree), "task-5")
        self.root = worktree
        own = worktree / own.relative_to(self.tmp / "repo")
        own.write_text(own.read_text().replace("title: own", "title: Own"))
        self.commit()
        own.write_text(own.read_text().replace("created:", "depends_on: [task-3]\ncreated:"))
        bad = self.ticket("9", "bad", False)
        bad.write_text("not frontmatter")
        provisional = self.ticket("K7Q2MX", "new")
        numbered = self.ticket("10", "numbered")
        numbered_before = numbered.read_bytes()
        os.chdir(worktree)
        result = self.run_cli("fix", exit_code=1)
        assert "skipped: read from main" in result.output
        assert "TASK-9--bad.md: file must end with a newline" in result.output
        assert f"{numbered}: warning: skipped: read from main" in result.output
        assert numbered.read_bytes() == numbered_before
        assert bad.read_text() == "not frontmatter"
        assert "TASK-3" in own.read_text()
        assert "TASK-3" in provisional.read_text()

    def test_diverged_refs_fail(self):
        task = self.ticket("7", "seven", False)
        self.commit()
        self.git("checkout", "-b", "task-7")
        task.write_text(task.read_text() + "\nlocal\n")
        self.commit()
        self.git("checkout", "main")
        self.git("checkout", "-b", "remote-fixture")
        task.write_text(task.read_text() + "\nremote\n")
        self.commit()
        self.git("update-ref", "refs/remotes/origin/task-7", "HEAD")
        self.git("checkout", "main")
        result = self.run_cli("fix", exit_code=1)
        assert "task-7" in result.output
        assert "origin/task-7" in result.output
