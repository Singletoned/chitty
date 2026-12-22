import os
import shlex
import subprocess
import sys
from pathlib import Path

import pytest

from chitty.config import CHITTY_VERSION
from tests.conftest import CliRepo


class AutocommitRepo(CliRepo):
    cleanups: list

    def add_cleanup(self, function, *args, **kwargs) -> None:
        self.cleanups.append((function, args, kwargs))

    def set_up(self) -> None:
        config = self.root / "chitty.toml"
        config.write_text(config.read_text().replace("autocommit = false", "autocommit = true"))
        self.git("init", "--quiet", "-b", "main")
        self.git("config", "user.email", "test@example.com")
        self.git("config", "user.name", "Test")
        self.git("add", "chitty.toml")
        self.git("commit", "--quiet", "-m", "init")

    def git(self, *args: str) -> str:
        result = subprocess.run(
            ["git", *args], cwd=self.root, capture_output=True, text=True, check=True
        )
        return result.stdout

    def last_commit(self) -> tuple[str, list[str]]:
        subject = self.git("log", "-1", "--format=%s").strip()
        files = self.git("show", "--no-renames", "--name-status", "--format=", "HEAD").splitlines()
        return subject, files

    def last_message(self) -> str:
        return self.git("log", "-1", "--format=%B").strip()

    def stale_linked_worktree(self) -> Path:
        self.run("init")
        self.git("add", "--all")
        self.git("commit", "--allow-empty", "--quiet", "-m", "setup")
        worktree = self.tmp / "worktree"
        self.git("worktree", "add", "--quiet", "-b", "ticket", str(worktree))
        self.add_cleanup(
            subprocess.run,
            ["git", "worktree", "remove", "--force", str(worktree)],
            cwd=self.root,
            check=True,
        )
        config = worktree / "chitty.toml"
        config.write_text(config.read_text().replace(CHITTY_VERSION, "0.0.0"))
        subprocess.run(["git", "commit", "--quiet", "-am", "stale"], cwd=worktree, check=True)
        os.chdir(worktree)
        return worktree


@pytest.fixture
def autocommit(cli: CliRepo):
    case = AutocommitRepo(cli.tmp, cli.root, cli.config_home)
    case.cleanups = []
    case.set_up()
    yield case
    for function, args, kwargs in reversed(case.cleanups):
        function(*args, **kwargs)


def test_stale_setup_is_upgraded_in_a_separate_commit_before_a_write(autocommit: AutocommitRepo):
    """A stale setup is upgraded in its own commit before the write, so ticket commits never carry
    setup changes.
    """
    config = autocommit.root / "chitty.toml"
    config.write_text(config.read_text().replace(CHITTY_VERSION, "0.0.0"))
    autocommit.git("add", "chitty.toml")
    autocommit.git("commit", "--quiet", "-m", "stale setup")

    autocommit.run("add", "-s", "todo", "First", "-d", "x")

    subjects = autocommit.git("log", "-2", "--format=%s").splitlines()
    assert subjects == ["chitty: add TASK-1 First", "chitty: upgrade repository setup"]
    assert CHITTY_VERSION in config.read_text()


def test_linked_worktree_warns_only_for_newer_or_unreadable_setup(autocommit: AutocommitRepo):
    worktree = autocommit.stale_linked_worktree()
    config = worktree / "chitty.toml"
    original = config.read_text()
    line = 'chitty_version = "0.0.0"\n'
    newer = f"{int(CHITTY_VERSION.split('.')[0]) + 1}.0.0"
    for version in ("0.0.0", None, newer, "1.0rc1"):
        replacement = "" if version is None else f'chitty_version = "{version}"\n'
        config.write_text(original.replace(line, replacement))
        stderr = autocommit.run("list").stderr
        if version in ("0.0.0", None):
            assert "warning:" not in stderr
        else:
            assert "warning:" in stderr and version in stderr
    os.chdir(autocommit.root)
    main_config = autocommit.root / "chitty.toml"
    main_config.write_text(main_config.read_text().replace(CHITTY_VERSION, "0.0.0"))
    assert "chitty init" in autocommit.run("list").stderr


def test_linked_worktree_write_does_not_upgrade_setup(autocommit: AutocommitRepo):
    """A write in a linked worktree never upgrades setup files, so ticket branches don't change
    `chitty.toml` or `AGENTS.md`.
    """
    worktree = autocommit.stale_linked_worktree()
    config = (worktree / "chitty.toml").read_text()
    agents = (worktree / "AGENTS.md").read_text()
    before = autocommit.git("rev-parse", "HEAD").strip()

    autocommit.run("add", "-s", "todo", "First", "-d", "x")

    assert (worktree / "chitty.toml").read_text() == config
    assert (worktree / "AGENTS.md").read_text() == agents
    log = subprocess.run(
        ["git", "log", "--format=%s", f"{before}..HEAD"],
        cwd=worktree,
        capture_output=True,
        text=True,
        check=True,
    ).stdout
    assert "chitty: upgrade repository setup" not in log
    assert "chitty: add TASK-" in log


def test_linked_worktree_write_with_stale_setup_succeeds_without_autocommit(
    autocommit: AutocommitRepo,
):
    """A stale setup does not block writes in a linked worktree with autocommit off."""
    worktree = autocommit.stale_linked_worktree()
    config = worktree / "chitty.toml"
    config.write_text(config.read_text().replace("autocommit = true", "autocommit = false"))

    autocommit.run("add", "-s", "todo", "First", "-d", "x")

    assert list((worktree / "chitty" / "tasks").glob("TASK-*--first.md"))


def test_each_write_is_one_commit_of_its_own_paths(autocommit: AutocommitRepo):
    """Each write is one commit of only its own ticket paths with `Task:` trailers, and no-op edits
    commit nothing, so user-staged files are left alone.
    """
    (autocommit.root / "unrelated.txt").write_text("staged by the user\n")
    autocommit.git("add", "unrelated.txt")
    autocommit.run("add", "-s", "todo", "Blocker", "-d", "x")
    assert autocommit.last_commit() == (
        "chitty: add TASK-1 Blocker",
        ["A\tchitty/tasks/TASK-1--blocker.md"],
    )
    assert autocommit.last_message() == "chitty: add TASK-1 Blocker\n\nTask: TASK-1"
    autocommit.run("add", "-s", "todo", "Blocked", "-d", "x", "--depends-on", "1")
    autocommit.run("edit", "1", "-s", "doing")
    assert autocommit.last_commit()[0] == "chitty: edit TASK-1 Blocker"
    commits = int(autocommit.git("rev-list", "--count", "HEAD"))
    autocommit.run("edit", "1", "-s", "doing")
    assert int(autocommit.git("rev-list", "--count", "HEAD")) == commits
    autocommit.run("archive", "2")
    assert autocommit.last_commit()[0] == "chitty: archive TASK-2 Blocked"
    assert "A  unrelated.txt" in autocommit.git("status", "--porcelain")
    assert autocommit.git("status", "--porcelain", "chitty") == ""


def test_renaming_a_task_commits_both_paths_without_unrelated_staged_files(
    autocommit: AutocommitRepo,
):
    """A title change commits both old and new paths and leaves the user's staged files staged."""
    autocommit.run("add", "-s", "todo", "Original", "-d", "x")
    (autocommit.root / "unrelated.txt").write_text("staged by the user\n")
    autocommit.git("add", "unrelated.txt")

    autocommit.run("edit", "1", "--title", "Renamed")

    assert autocommit.last_commit() == (
        "chitty: edit TASK-1 Renamed",
        [
            "D\tchitty/tasks/TASK-1--original.md",
            "A\tchitty/tasks/TASK-1--renamed.md",
        ],
    )
    assert autocommit.git("status", "--porcelain", "chitty") == ""
    assert autocommit.git("status", "--porcelain") == "A  unrelated.txt\n"


def test_failed_autocommit_restores_the_index(autocommit: AutocommitRepo):
    """A failed autocommit leaves nothing of Chitty's staged, so the user's next commit doesn't
    sweep it in.
    """
    hook = autocommit.root / ".git/hooks/pre-commit"
    hook.write_text("#!/bin/sh\nexit 1\n")
    hook.chmod(0o755)

    autocommit.run("add", "-s", "todo", "Blocked", "-d", "x", exit_code=1)

    assert autocommit.git("status", "--porcelain", "chitty") == ""


def test_delete_mode_preserves_ids_from_git_history(autocommit: AutocommitRepo):
    """In delete-archive mode new IDs skip numbers found in Git history, so deleted tickets' IDs are
    never reused.
    """
    config = autocommit.root / "chitty.toml"
    config.write_text(
        config.read_text().replace("[contexts.tasks]", 'archive = "delete"\n\n[contexts.tasks]')
    )
    autocommit.git("add", "chitty.toml")
    autocommit.git("commit", "--quiet", "-m", "configure delete mode")
    autocommit.run("add", "-s", "todo", "First done", "-d", "x")
    autocommit.run("add", "-s", "todo", "Second done", "-d", "x")
    autocommit.run("edit", "1", "-s", "review")
    autocommit.run(
        "edit",
        "1",
        "-s",
        "done",
        "--note",
        "Reviewed: ready.",
        "--override-review-independence",
    )
    autocommit.run("edit", "2", "-s", "review")
    autocommit.run(
        "edit",
        "2",
        "-s",
        "done",
        "--note",
        "Reviewed: ready.",
        "--override-review-independence",
    )

    autocommit.run("archive")
    assert autocommit.run("add", "-s", "todo", "Third", "-d", "x").stdout.split()[1] == "TASK-3"
    (autocommit.root / "chitty/tasks/TASK-3--third.md").unlink()
    assert autocommit.run("add", "-s", "todo", "Fourth", "-d", "x").stdout.split()[1] == "TASK-4"


def test_archive_done_tasks_makes_one_commit(autocommit: AutocommitRepo):
    """Archiving done tickets across contexts makes one commit listing each ticket, keeping history
    short.
    """
    autocommit.run("add", "-s", "todo", "Task done", "-d", "x")
    from tests.support import ticket_file

    ticket_file(autocommit.root, "human", "HUMAN-1", "x", title="Human done")
    autocommit.git("add", "chitty/human")
    autocommit.git("commit", "-m", "fixture human ticket")
    autocommit.run("edit", "1", "-s", "review")
    autocommit.run(
        "edit",
        "1",
        "-s",
        "done",
        "--note",
        "Reviewed: ready.",
        "--override-review-independence",
    )
    autocommit.run("edit", "HUMAN-1", "-s", "review")
    autocommit.run(
        "edit",
        "HUMAN-1",
        "-s",
        "done",
        "--note",
        "Reviewed: ready.",
        "--override-review-independence",
    )
    commits = int(autocommit.git("rev-list", "--count", "HEAD"))

    autocommit.run("archive")

    assert int(autocommit.git("rev-list", "--count", "HEAD")) == commits + 1
    assert len(autocommit.last_commit()[1]) == 4
    assert (
        autocommit.last_message()
        == "chitty: archive done tasks HUMAN-1 Human done\n\nTask: TASK-1\nTask: HUMAN-1"
    )


def test_import_runs_autoformat_and_autocommit(autocommit: AutocommitRepo):
    """`import backlog-md` formats, commits and removes the old files in one commit, so a migration
    lands clean.
    """
    formatter = autocommit.tmp / "formatter.py"
    formatter.write_text(
        "import pathlib, sys\n"
        "path = pathlib.Path(sys.argv[1])\n"
        "path.write_text(path.read_text().replace('Legacy description.', 'Formatted.'))\n"
    )
    config = autocommit.root / "chitty.toml"
    command = f"{shlex.quote(sys.executable)} {shlex.quote(str(formatter))}"
    config.write_text(
        config.read_text().replace(
            "[contexts.tasks]", f'autoformat = "{command}"\n\n[contexts.tasks]'
        )
    )
    legacy = autocommit.root / "backlog/tasks"
    legacy.mkdir(parents=True)
    (legacy / "task-1.md").write_text(
        "---\nid: TASK-1\ntitle: Legacy\nstatus: To Do\n"
        "created_date: '2026-10-20'\n---\n\n## Description\n\nLegacy description.\n"
    )
    (autocommit.root / "AGENTS.md").write_text("## Backlog.md Workflow\n\nOld instructions.\n")
    autocommit.git("add", "backlog", "AGENTS.md", "chitty.toml")
    autocommit.git("commit", "--quiet", "-m", "legacy backlog")

    autocommit.run("import", "backlog-md")

    assert "Formatted." in autocommit.git("show", "HEAD:chitty/tasks/TASK-1--legacy.md")
    assert "## Chitty" in autocommit.git("show", "HEAD:AGENTS.md")
    assert "D\tbacklog/tasks/task-1.md" in autocommit.last_commit()[1]
    assert autocommit.last_commit()[0] == "chitty: import TASK-1 Legacy"


def test_autoformat_runs_before_autocommit(autocommit: AutocommitRepo):
    """The configured formatter runs before the commit, so committed tickets are
    already formatted.
    """
    formatter = autocommit.tmp / "formatter.py"
    formatter.write_text(
        "import pathlib, sys\n"
        "path = pathlib.Path(sys.argv[1])\n"
        "path.write_text(path.read_text().replace('Describe.', 'Formatted.'))\n"
    )
    config = autocommit.root / "chitty.toml"
    command = f"{shlex.quote(sys.executable)} {shlex.quote(str(formatter))}"
    config.write_text(
        config.read_text().replace(
            "[contexts.tasks]", f'autoformat = "{command}"\n\n[contexts.tasks]'
        )
    )

    autocommit.run("add", "-s", "todo", "Formatted", "-d", "Describe.")

    assert "Formatted." in autocommit.git("show", "HEAD:chitty/tasks/TASK-1--formatted.md")


def test_fix_runs_before_autocommit(autocommit: AutocommitRepo):
    """Automatic fixes such as ID case run before the commit, so committed tickets are canonical."""
    autocommit.run("add", "-s", "todo", "Blocker", "-d", "x")
    autocommit.run("add", "-s", "todo", "Dependent", "-d", "x", "--depends-on", "1")
    path = autocommit.root / "chitty/tasks/TASK-2--dependent.md"
    path.write_text(path.read_text().replace("TASK-1", "task-1"))

    autocommit.run("note", "2", "Trigger autocommit.")

    assert "- TASK-1" in autocommit.git("show", "HEAD:chitty/tasks/TASK-2--dependent.md")


def test_failure_is_loud(autocommit: AutocommitRepo):
    """A failed commit exits non-zero and shows Git's output, so hook failures are never hidden."""
    autocommit.git("config", "core.hooksPath", str(autocommit.tmp / "hooks"))
    hook = autocommit.tmp / "hooks" / "pre-commit"
    hook.parent.mkdir()
    hook.write_text("#!/bin/sh\necho nope >&2\nexit 1\n")
    hook.chmod(0o755)
    result = autocommit.run("add", "-s", "todo", "X", "-d", "x", exit_code=1)
    assert "autocommit failed" in result.stderr
    assert "nope" in result.stderr
