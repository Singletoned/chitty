import json
import subprocess
from contextlib import chdir
from pathlib import Path
from unittest.mock import patch

import pytest

from chitty import locks, mcp
from chitty.ids import TaskId
from chitty.store import Repo, branch_change_warning
from tests.conftest import CliRepo


class PlanningWorktreesRepo(CliRepo):
    cleanups: list

    def add_cleanup(self, function, *args, **kwargs) -> None:
        self.cleanups.append((function, args, kwargs))

    def git(self, *args: str, cwd: Path | None = None) -> str:
        return subprocess.run(
            ["git", *args], cwd=cwd or self.root, capture_output=True, text=True, check=True
        ).stdout.strip()

    def set_up(self) -> None:
        config = self.root / "chitty.toml"
        config.write_text(config.read_text().replace("autocommit = false", "autocommit = true"))
        self.git("init", "-b", "main")
        self.git("config", "user.name", "Fixture")
        self.git("config", "user.email", "fixture@example.com")
        self.commit()
        self.run("init")
        self.path = Path(self.json("add", "-s", "todo", "First", "-d", "Initial body.")["path"])
        self.other = Path(self.json("add", "-s", "todo", "Second", "-d", "Other body.")["path"])
        self.plan = self.tmp / "plan"
        self.git("worktree", "add", "-b", "plan/one", str(self.plan))
        self.add_cleanup(self.git, "worktree", "remove", "--force", str(self.plan))

    def commit(self):
        self.git("add", "-A")
        self.git("commit", "-qm", "fixture")

    def snapshot(self):
        git_dir = Path(self.git("rev-parse", "--absolute-git-dir", cwd=self.plan))
        return (
            self.git("rev-parse", "HEAD", cwd=self.plan),
            (git_dir / "index").read_bytes(),
            {path: path.read_bytes() for path in (self.plan / "chitty").rglob("*.md")},
        )

    def assert_warning(self, ref: str, status: str | None):
        with chdir(self.plan):
            result = self.run("edit", "TASK-1", "--note", "Draft")
        expected = branch_change_warning(TaskId("TASK", 1), ref, status)
        assert expected in result.stdout
        assert "Draft" in self.git("show", "HEAD:chitty/tasks/TASK-1--first.md", cwd=self.plan)


@pytest.fixture
def planning_worktrees(cli: CliRepo):
    case = PlanningWorktreesRepo(cli.tmp, cli.root, cli.config_home)
    case.cleanups = []
    case.set_up()
    yield case
    for function, args, kwargs in reversed(case.cleanups):
        function(*args, **kwargs)


def test_isolated_edit_and_show(
    planning_worktrees: PlanningWorktreesRepo, subtests: pytest.Subtests
):
    """In a planning worktree, edits commit to its branch and `show`, `path` and MCP see the draft,
    while `main` and its checkout stay unchanged.
    """
    head = planning_worktrees.git("rev-parse", "HEAD")
    before = planning_worktrees.path.read_bytes()
    with chdir(planning_worktrees.plan):
        planning_worktrees.run("edit", "TASK-1", "--title", "Draft title")
        assert "title: Draft title" in planning_worktrees.run("show", "TASK-1").stdout
        draft = planning_worktrees.json("show", "TASK-1")
        assert draft["title"] == "Draft title"
        expected = planning_worktrees.plan / "chitty/tasks/TASK-1--draft-title.md"
        assert Path(draft["path"]) == expected
        for frontend in ("cli", "mcp"):
            with subtests.test(frontend=frontend):
                result = (
                    planning_worktrees.run("path", "TASK-1").stdout.strip()
                    if frontend == "cli"
                    else mcp.path("TASK-1")["path"]
                )
                assert Path(result) == expected
    assert planning_worktrees.git("rev-parse", "HEAD^", cwd=planning_worktrees.plan) == head
    assert planning_worktrees.git("rev-parse", "HEAD") == head
    assert planning_worktrees.path.read_bytes() == before
    assert planning_worktrees.json("show", "TASK-1")["title"] == "First"
    stored = Repo.open(planning_worktrees.root).lookup(TaskId.parse("TASK-1"))
    assert stored is not None
    assert stored.path == planning_worktrees.path
    assert stored.task.frontmatter.title == "First"


def test_list_check_and_references_use_local_draft(planning_worktrees: PlanningWorktreesRepo):
    """In a planning worktree, `list`, `check` and promotion references read the local drafts, so
    planners see their own changes.
    """
    with chdir(planning_worktrees.plan):
        planning_worktrees.run("edit", "TASK-1", "-s", "planning", "--title", "Draft title")
        planning_worktrees.run("edit", "TASK-2", "-s", "planning", "-d", "See TASK-1.")
        tasks = {task["id"]: task for task in planning_worktrees.json("list", "--all")}
        assert tasks["TASK-1"]["title"] == "Draft title"
        assert tasks["TASK-1"]["status"] == "planning"
        assert "skipped: read from main" not in planning_worktrees.run("check").stdout
        result = planning_worktrees.run("edit", "TASK-2", "-s", "todo")
        assert "TASK-1 planning Draft title" in result.stdout


def test_sequential_renumber_rewrites_previously_renumbered_ticket(
    planning_worktrees: PlanningWorktreesRepo,
):
    """Renumbering two branch tickets in turn rewrites the first ticket's reference to the second's
    new ID, so links survive renumbering.
    """
    with chdir(planning_worktrees.plan):
        b = planning_worktrees.json("add", "-s", "todo", "B", "-d", "Body")
        a = planning_worktrees.json("add", "-s", "todo", "A", "-d", f"See {b['id']}.")
        planning_worktrees.run("renumber", a["path"])
        planning_worktrees.run("renumber", b["path"])
        a_path = next((planning_worktrees.plan / "chitty/tasks").glob("TASK-*--a.md"))
        b_path = next((planning_worktrees.plan / "chitty/tasks").glob("TASK-*--b.md"))
        b_id = b_path.name.split("--", 1)[0]
        assert b_id in a_path.read_text()
        assert b["id"] not in a_path.read_text()
        assert b_id in {task["id"] for task in planning_worktrees.json("list", "--all")}


def test_cli_one_ticket_commands_on_branches(
    planning_worktrees: PlanningWorktreesRepo, subtests: pytest.Subtests
):
    """`note`, `edit` and `archive` on `plan/` and `hotfix/` branches commit there and leave `main`
    alone.
    """
    for branch in ("plan/one", "hotfix/x"):
        with subtests.test(branch=branch):
            worktree = (
                planning_worktrees.plan
                if branch == "plan/one"
                else planning_worktrees.tmp / "hotfix"
            )
            if branch != "plan/one":
                planning_worktrees.git("worktree", "add", "-b", branch, str(worktree), "main")
                planning_worktrees.add_cleanup(
                    planning_worktrees.git, "worktree", "remove", "--force", str(worktree)
                )
            head = planning_worktrees.git("rev-parse", "main")
            before = planning_worktrees.path.read_bytes()
            with chdir(worktree):
                planning_worktrees.run("note", "TASK-1", "Branch note")
                planning_worktrees.run("edit", "TASK-1", "--title", "Branch title")
                planning_worktrees.run("archive", "TASK-1")
            assert planning_worktrees.git("rev-list", "--count", "main..HEAD", cwd=worktree) == "3"
            assert planning_worktrees.git("rev-parse", "main") == head
            assert planning_worktrees.path.read_bytes() == before
            assert (worktree / "chitty/tasks/archive/TASK-1--branch-title.md").exists()
            if branch == "plan/one":
                planning_worktrees.git("reset", "--hard", "main", cwd=worktree)


def test_mcp_one_ticket_commands_on_hotfix(planning_worktrees: PlanningWorktreesRepo):
    """MCP `edit`, `note` and `archive` on a `hotfix/` branch commit there without warnings and
    leave `main` alone.
    """
    worktree = planning_worktrees.tmp / "hotfix"
    planning_worktrees.git("worktree", "add", "-b", "hotfix/x", str(worktree), "main")
    planning_worktrees.add_cleanup(
        planning_worktrees.git, "worktree", "remove", "--force", str(worktree)
    )
    head = planning_worktrees.git("rev-parse", "main")
    before = planning_worktrees.path.read_bytes()
    with chdir(worktree):
        edit = mcp.edit("TASK-1", title="Branch title")
        assert mcp.show("TASK-1")["title"] == "Branch title"
        note = mcp.note("TASK-1", "Branch note")
        archive = mcp.archive("TASK-1")
        for result in (edit, note, archive):
            assert "warnings" not in result
    assert planning_worktrees.git("rev-list", "--count", "main..HEAD", cwd=worktree) == "3"
    assert planning_worktrees.git("rev-parse", "main") == head
    assert planning_worktrees.path.read_bytes() == before
    assert (worktree / "chitty/tasks/archive/TASK-1--branch-title.md").exists()


def test_branch_selection(planning_worktrees: PlanningWorktreesRepo, subtests: pytest.Subtests):
    """Only branches other than `main` and a ticket's own `task-<n>` branch count as planning
    branches.
    """
    repo = Repo.open(planning_worktrees.root)
    for branch, expected in (("main", None), ("task-1", None), ("hotfix/x", "hotfix/x")):
        with (
            subtests.test(branch=branch),
            patch.object(repo, "_current_branch", return_value=branch),
        ):
            assert repo.planning_branch() == expected


def test_archive_requires_local_copy_and_move(planning_worktrees: PlanningWorktreesRepo):
    """Archiving on a planning branch is refused without a local draft or with `archive = "delete"`,
    and the file stays put.
    """
    with chdir(planning_worktrees.plan):
        local = planning_worktrees.plan / planning_worktrees.path.relative_to(
            planning_worktrees.root
        )
        local.unlink()
        result = planning_worktrees.run("archive", "TASK-1", exit_code=1)
        assert "no local draft" in result.stderr
        planning_worktrees.git("restore", str(local), cwd=planning_worktrees.plan)
        config = planning_worktrees.plan / "chitty.toml"
        config.write_text(config.read_text().replace('archive = "move"', 'archive = "delete"'))
        result = planning_worktrees.run("archive", "TASK-1", exit_code=1)
        assert 'archiving on a branch needs archive = "move"' in result.stderr
        assert local.exists()


def test_main_conflict(planning_worktrees: PlanningWorktreesRepo):
    """Editing a branch draft of a ticket that `main` has since changed warns to merge, and still
    commits the edit.
    """
    planning_worktrees.path.write_text(
        planning_worktrees.path.read_text().replace("Initial body.", "Main changed.")
    )
    planning_worktrees.commit()
    planning_worktrees.assert_warning("refs/heads/main", "todo")


def test_main_conflict_mcp_note_and_archive(
    planning_worktrees: PlanningWorktreesRepo, subtests: pytest.Subtests
):
    """MCP `note` and `archive` return the same changed-on-`main` warning as the CLI, so both front
    ends tell the agent to merge.
    """
    planning_worktrees.path.write_text(
        planning_worktrees.path.read_text().replace("Initial body.", "Main changed.")
    )
    planning_worktrees.commit()
    expected = [branch_change_warning(TaskId("TASK", 1), "refs/heads/main", "todo")]
    with chdir(planning_worktrees.plan):
        note = mcp.note("TASK-1", "Draft")
        archive = mcp.archive("TASK-1")
        assert isinstance(archive, dict)
        for command, result in (("note", note), ("archive", archive)):
            with subtests.test(command=command):
                assert result["warnings"] == expected


def test_main_conflict_other_commands(
    planning_worktrees: PlanningWorktreesRepo, subtests: pytest.Subtests
):
    """`note`, `archive` and status edits on a branch all warn when `main` changed the ticket, and
    still use the local draft.
    """
    with chdir(planning_worktrees.plan):
        planning_worktrees.run("edit", "TASK-1", "-s", "planning")
    planning_worktrees.path.write_text(
        planning_worktrees.path.read_text().replace("Initial body.", "Main changed.")
    )
    planning_worktrees.commit()
    for args in (
        ("note", "TASK-1", "Draft"),
        ("archive", "TASK-1"),
        ("edit", "TASK-1", "-s", "cold-read"),
    ):
        with subtests.test(args=args), chdir(planning_worktrees.plan):
            result = planning_worktrees.run(*args)
            warning = branch_change_warning(TaskId("TASK", 1), "refs/heads/main", "todo")
            assert warning in result.stdout
            if args[0] == "note":
                assert "Draft" in planning_worktrees.git(
                    "show", "HEAD:chitty/tasks/TASK-1--first.md", cwd=planning_worktrees.plan
                )
            if args[-1] == "cold-read":
                assert "skipped: read from main" not in result.stdout
            planning_worktrees.git("reset", "--hard", "HEAD^", cwd=planning_worktrees.plan)


def test_sibling_rename_conflict(planning_worktrees: PlanningWorktreesRepo):
    """Renaming the ticket on a sibling branch triggers the merge warning, naming that branch."""
    planning_worktrees.git("switch", "-c", "plan/two")
    renamed = planning_worktrees.path.with_name("TASK-1--renamed.md")
    renamed.write_text(
        planning_worktrees.path.read_text().replace("title: First", "title: Renamed")
    )
    planning_worktrees.path.unlink()
    planning_worktrees.commit()
    planning_worktrees.git("switch", "main")
    planning_worktrees.assert_warning("refs/heads/plan/two", "todo")


def test_ticket_deletion_conflict(planning_worktrees: PlanningWorktreesRepo):
    """Deleting the ticket on another branch triggers the merge warning with status `deleted`."""
    planning_worktrees.git("switch", "-c", "task-1")
    planning_worktrees.path.unlink()
    planning_worktrees.commit()
    planning_worktrees.git("switch", "main")
    planning_worktrees.assert_warning("refs/heads/task-1", None)


def test_remote_only_conflict_and_negative_control(planning_worktrees: PlanningWorktreesRepo):
    """A change that exists only on a remote branch triggers the merge warning, and no warning
    appears when no conflict is found.
    """
    planning_worktrees.git("switch", "-c", "feature")
    planning_worktrees.path.write_text(
        planning_worktrees.path.read_text().replace("Initial body.", "Remote changed.")
    )
    planning_worktrees.commit()
    planning_worktrees.git("update-ref", "refs/remotes/origin/feature", "HEAD")
    planning_worktrees.git("switch", "main")
    planning_worktrees.git("branch", "-D", "feature")
    ref = "refs/remotes/origin/feature"
    planning_worktrees.assert_warning(ref, "todo")
    with (
        patch.object(Repo, "_planning_conflict_warnings", return_value=[]),
        chdir(planning_worktrees.plan),
    ):
        result = planning_worktrees.run("note", "TASK-1", "Another draft")
        assert "also changed on" not in result.stdout


def test_no_local_copy_refuses_edit_but_show_falls_back(planning_worktrees: PlanningWorktreesRepo):
    """Without a local draft, editing on a planning branch is refused with no change, while `show`
    falls back to `main`'s copy.
    """
    (
        planning_worktrees.plan / planning_worktrees.path.relative_to(planning_worktrees.root)
    ).unlink()
    before = planning_worktrees.snapshot()
    with chdir(planning_worktrees.plan):
        failed = planning_worktrees.run("edit", "TASK-1", "--note", "Not local", exit_code=1)
        assert f"no local draft for TASK-1 in {planning_worktrees.plan / 'chitty'}" in failed.stderr
        assert planning_worktrees.json("show", "TASK-1")["title"] == "First"
    assert planning_worktrees.snapshot() == before


def test_idle_branch_and_live_runner_lock(planning_worktrees: PlanningWorktreesRepo):
    """Planning edits warn to coordinate only while a runner holds the ticket's lock, not merely
    because a `task-<n>` branch exists.
    """
    planning_worktrees.git("branch", "task-1")
    planning_worktrees.git("switch", "-c", "plan/two")
    planning_worktrees.other.write_text(
        planning_worktrees.other.read_text().replace("Other body.", "Sibling changed.")
    )
    planning_worktrees.commit()
    planning_worktrees.git("switch", "main")
    with chdir(planning_worktrees.plan):
        idle = planning_worktrees.run("edit", "TASK-1", "--note", "Before lock")
        with locks.run_lock(planning_worktrees.root, "TASK-1", actor="other-worker", mode="work"):
            held = planning_worktrees.run("edit", "TASK-1", "--note", "During lock", "--json")
        released = planning_worktrees.run("edit", "TASK-1", "--note", "After lock")
        assert json.loads(held.stdout)["id"] == "TASK-1"
    assert "TASK-1" not in idle.stderr
    assert "TASK-1" in held.stderr
    assert "task-1" in held.stderr
    assert "TASK-1" not in released.stderr
    assert (
        planning_worktrees.git("rev-list", "--count", "main..HEAD", cwd=planning_worktrees.plan)
        == "3"
    )
