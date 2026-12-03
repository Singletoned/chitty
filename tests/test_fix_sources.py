import subprocess
from dataclasses import dataclass

import pytest

from tests.conftest import CliRepo


@dataclass
class FixRepo(CliRepo):
    def git(self, *args):
        return subprocess.run(
            ["git", *args], cwd=self.root, check=True, text=True, capture_output=True
        ).stdout.strip()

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


@pytest.fixture
def fix(cli: CliRepo) -> FixRepo:
    fix = FixRepo(cli.tmp, cli.root, cli.config_home)
    fix.git("init", "-b", "main")
    fix.git("config", "user.name", "Test")
    fix.git("config", "user.email", "test@example.com")
    fix.ticket("3", "dependency", False)
    return fix


def test_planning_edit_repairs_and_commits_draft(fix: FixRepo):
    """An edit on a `plan/` branch repairs the ticket's lower-case dependency and commits both
    together, so drafts stay valid.
    """
    config = fix.root / "chitty.toml"
    config.write_text(config.read_text().replace("autocommit = false", "autocommit = true"))
    task = fix.ticket("5", "own")
    fix.commit()
    fix.git("checkout", "-b", "plan/x")

    fix.run("edit", "TASK-5", "--note", "x")

    committed = fix.git("show", f"HEAD:{task.relative_to(fix.root)}")
    assert "  - TASK-3" in committed
    assert "x" in committed


def test_main_copy_with_branch_ahead_on_other_file(fix: FixRepo):
    """`chitty fix` on `main` skips a ticket whose branch is ahead, still fixing others, so it never
    edits a stale copy.
    """
    task = fix.ticket("5", "own")
    other = fix.ticket("6", "other")
    fix.commit()
    fix.git("checkout", "-b", "task-5")
    (fix.root / "unrelated").write_text("changed\n")
    fix.commit()
    fix.git("checkout", "main")
    before = task.read_bytes()
    head = fix.git("rev-parse", "HEAD")
    result = fix.run("fix", exit_code=1)
    assert "skipped: read from task-5" in result.output
    assert task.read_bytes() == before
    assert "TASK-3" in other.read_text()
    assert fix.git("rev-parse", "HEAD") == head


def test_main_branch_and_renamed_file(fix: FixRepo):
    """`chitty fix` skips a ticket renamed on its branch, and a path filter limits warnings to the
    files named.
    """
    old = fix.ticket("5", "old")
    other = fix.ticket("6", "other")
    fix.commit()
    fix.git("checkout", "-b", "task-5")
    fix.git("mv", str(old), str(old.with_name("TASK-5--new.md")))
    fix.commit()
    fix.git("checkout", "main")
    before = old.read_bytes()
    head = fix.git("rev-parse", "HEAD")
    filtered = fix.run("fix", str(other))
    assert "TASK-5" not in filtered.output
    result = fix.run("fix", exit_code=1)
    assert "skipped: read from task-5" in result.output
    assert old.read_bytes() == before
    assert "TASK-3" in other.read_text()
    assert fix.git("rev-parse", "HEAD") == head


def test_duplicate_files_and_filter(fix: FixRepo):
    """`chitty fix` and `chitty check` refuse to touch two files sharing one ID, and a path filter
    reports only the files named.
    """
    a = fix.ticket("6", "a")
    b = fix.ticket("6", "b")
    fix.commit()
    before = (a.read_bytes(), b.read_bytes())
    result = fix.run("fix", exit_code=1)
    for path in (a, b):
        assert f"{path}: warning: skipped: TASK-6 is used by more than one file" in result.output
    assert (a.read_bytes(), b.read_bytes()) == before
    result = fix.run("fix", str(a), exit_code=1)
    assert "skipped: TASK-6 is used by more than one file" in result.output
    assert f"{b}: warning: skipped" not in result.output
    assert (a.read_bytes(), b.read_bytes()) == before
    assert "used by more than one file" in fix.run("check", exit_code=1).output


def test_worktree_sources_and_malformed(fix: FixRepo, monkeypatch: pytest.MonkeyPatch):
    """In a worktree, `chitty fix` repairs the branch's own and provisional tickets, skips tickets
    whose latest copy is on `main`, and reports malformed files.
    """
    own = fix.ticket("5", "own", False)
    fix.ticket("6", "other", False)
    fix.commit()
    fix.git("branch", "task-5")
    worktree = fix.tmp / "task-5"
    fix.git("worktree", "add", str(worktree), "task-5")
    fix.root = worktree
    own = worktree / own.relative_to(fix.tmp / "repo")
    own.write_text(own.read_text().replace("title: own", "title: Own"))
    fix.commit()
    own.write_text(own.read_text().replace("created:", "depends_on: [task-3]\ncreated:"))
    bad = fix.ticket("9", "bad", False)
    bad.write_text("not frontmatter")
    provisional = fix.ticket("K7Q2MX", "new")
    numbered = fix.ticket("10", "numbered")
    numbered_before = numbered.read_bytes()
    monkeypatch.chdir(worktree)
    result = fix.run("fix", exit_code=1)
    assert "skipped: read from main" in result.output
    assert "TASK-9--bad.md: file must end with a newline" in result.output
    assert f"{numbered}: warning: skipped: read from main" in result.output
    assert numbered.read_bytes() == numbered_before
    assert bad.read_text() == "not frontmatter"
    assert "TASK-3" in own.read_text()
    assert "TASK-3" in provisional.read_text()


def test_diverged_refs_fail(fix: FixRepo):
    """`chitty fix` fails naming both refs when a ticket branch and its remote have diverged, rather
    than picking one.
    """
    task = fix.ticket("7", "seven", False)
    fix.commit()
    fix.git("checkout", "-b", "task-7")
    task.write_text(task.read_text() + "\nlocal\n")
    fix.commit()
    fix.git("checkout", "main")
    fix.git("checkout", "-b", "remote-fixture")
    task.write_text(task.read_text() + "\nremote\n")
    fix.commit()
    fix.git("update-ref", "refs/remotes/origin/task-7", "HEAD")
    fix.git("checkout", "main")
    result = fix.run("fix", exit_code=1)
    assert "task-7" in result.output
    assert "origin/task-7" in result.output
