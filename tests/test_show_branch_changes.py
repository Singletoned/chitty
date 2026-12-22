import json
import os
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from hypothesis import given, settings
from hypothesis import strategies as st

from chitty import mcp
from chitty.ids import TaskId
from chitty.store import Repo
from tests import examples, support
from tests.conftest import CliRepo


def git(cli: CliRepo, *args: str) -> str:
    return support.git(cli.root, *args)


def init_git(cli: CliRepo) -> None:
    support.init_git(cli.root)


def commit(cli: CliRepo) -> None:
    support.commit_all(cli.root)


def fixture(cli: CliRepo):
    init_git(cli)
    path = cli.root / "chitty/tasks/TASK-1--example.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        "---\ntitle: example\nstatus: backlog\ncreated: 2026-01-01\n---\n"
        "\n## Description\n\nFixture.\n"
    )
    commit(cli)
    git(cli, "branch", "behind")
    path.write_text(path.read_text().replace("backlog", "doing"))
    commit(cli)
    git(cli, "switch", "-c", "plan/x")
    path.write_text(path.read_text().replace("doing", "todo"))
    commit(cli)
    git(cli, "switch", "main")
    git(cli, "switch", "-c", "plan/y")
    path.unlink()
    commit(cli)
    git(cli, "switch", "behind")
    (cli.root / "other").write_text("other")
    commit(cli)
    git(cli, "switch", "--orphan", "orphan")
    commit(cli)
    git(cli, "switch", "main")


@settings(max_examples=examples(50), deadline=None)
@given(
    st.lists(
        st.tuples(
            st.integers(min_value=0, max_value=2),
            st.sampled_from(["todo", "doing", "backlog", "delete", "leave", "unreadable"]),
        ),
        min_size=1,
        max_size=4,
    )
)
def test_branch_changes_property(cli: CliRepo, branches):
    """`branch_changes` lists exactly the branches that change the ticket's status or delete it, so
    `show` flags only real differences.
    """
    with TemporaryDirectory() as directory:
        root = Path(directory)

        def git(*args):
            return subprocess.run(
                ["git", *args], cwd=root, check=True, capture_output=True, text=True
            ).stdout.strip()

        git("init", "-b", "main")
        git("config", "user.name", "Test")
        git("config", "user.email", "test@example.com")
        path = root / "chitty/tasks/TASK-1--example.md"
        path.parent.mkdir(parents=True)

        def ticket(status):
            path.write_text(
                f"---\ntitle: example\nstatus: {status}\ncreated: 2026-01-01\n---\n"
                "\n## Description\n\nFixture.\n"
            )

        commits = []
        for status in ("backlog", "todo", "doing"):
            ticket(status)
            git("add", "-A")
            git("commit", "-m", status)
            commits.append(git("rev-parse", "HEAD"))
        expected = []
        for number, (split, action) in enumerate(branches):
            name = f"plan/b{number}"
            git("switch", "-c", name, commits[split])
            if action == "delete":
                path.unlink()
            elif action == "unreadable":
                path.write_text(path.read_text().replace("title:", "unknown: value\ntitle:", 1))
            elif action != "leave":
                ticket(action)
            (root / f"other{number}").write_text("other")
            git("add", "-A")
            git("commit", "-m", name)
            if action == "delete":
                expected.append((name, None))
            elif action not in ("leave", "doing") and action != ("backlog", "todo", "doing")[split]:
                expected.append((name, action))
        git("switch", "main")
        repo = Repo(root, Repo.open(cli.root).config)
        actual = repo.branch_changes(TaskId.parse("TASK-1"))
        assert [(c.branch, c.status) for c in actual] == expected


def test_unreadable_branch_copy(cli: CliRepo):
    init_git(cli)
    path = cli.root / "chitty/tasks/TASK-1--example.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        "---\ntitle: example\nstatus: backlog\ncreated: 2026-01-01\n---\n"
        "\n## Description\n\nFixture.\n"
    )
    commit(cli)
    branch = "backup/task-1-pre-rebase"
    git(cli, "switch", "-c", branch)
    path.write_text(path.read_text().replace("title:", "owner: someone\nparent: TASK-2\ntitle:", 1))
    commit(cli)
    git(cli, "switch", "main")

    assert f"changed on {branch}: unreadable" in cli.run("show", "TASK-1").stdout
    expected = [{"branch": branch, "status": "unreadable"}]
    assert json.loads(cli.run("show", "TASK-1", "--json").stdout)["changed_on"] == expected
    with patch.object(mcp, "_repo", return_value=Repo.open(cli.root)):
        assert mcp.show("TASK-1")["changed_on"] == expected
    lines = cli.run("list", "--all", "--search", "example").stdout.splitlines()
    assert next(line for line in lines if "TASK-1" in line).endswith("🌿")


def test_text(cli: CliRepo):
    """`show` prints a `changed on` line for each branch that changes the ticket."""
    fixture(cli)
    lines = cli.run("show", "TASK-1").stdout.splitlines()
    assert lines[:3] == [
        "changed on plan/x: todo",
        "changed on plan/y: deleted",
        "TASK-1",
    ]


def test_text_names_worktree(cli: CliRepo):
    fixture(cli)
    worktree = cli.root.parent / "plan-x"
    git(cli, "worktree", "add", str(worktree), "plan/x")
    git(cli, "update-ref", "refs/remotes/origin/plan/x", git(cli, "rev-parse", "plan/x"))
    lines = cli.run("show", "TASK-1").stdout.splitlines()
    assert lines[:4] == [
        "changed on origin/plan/x: todo",
        f"changed on plan/x: todo, in {worktree.resolve()}",
        "changed on plan/y: deleted",
        "TASK-1",
    ]


def test_json_and_mcp(cli: CliRepo):
    """JSON `show` and MCP `show` report the same `changed_on` list."""
    fixture(cli)
    expected = [{"branch": "plan/x", "status": "todo"}, {"branch": "plan/y", "status": None}]
    result = json.loads(cli.run("show", "TASK-1", "--json").stdout)
    with patch.object(mcp, "_repo", return_value=Repo.open(cli.root)):
        actual = mcp.show("TASK-1")
    assert result["changed_on"] == expected
    assert actual["changed_on"] == expected


def test_changed_path_with_newline_and_rename(cli: CliRepo):
    """A renamed ticket is found even when another changed path contains a newline."""
    fixture(cli)
    git(cli, "switch", "plan/x")
    old = cli.root / "chitty/tasks/TASK-1--example.md"
    new = cli.root / "chitty/tasks/TASK-1--renamed.md"
    old.rename(new)
    (cli.root / "line\nbreak").write_text("unrelated")
    commit(cli)
    git(cli, "switch", "main")
    changes = Repo.open(cli.root).branch_changes(TaskId.parse("TASK-1"))
    assert [(c.branch, c.status) for c in changes] == [("plan/x", "todo"), ("plan/y", None)]


def test_remote_twin_and_cache_invalidation(cli: CliRepo):
    """Remote branches are listed beside local ones, and a cache reset picks up new refs."""
    fixture(cli)
    repo = Repo.open(cli.root)
    task_id = TaskId.parse("TASK-1")
    assert [c.branch for c in repo.branch_changes(task_id)] == ["plan/x", "plan/y"]
    git(cli, "update-ref", "refs/remotes/origin/plan/x", git(cli, "rev-parse", "plan/x"))
    repo._invalidate()
    assert [c.branch for c in repo.branch_changes(task_id)] == [
        "origin/plan/x",
        "plan/x",
        "plan/y",
    ]


def test_off_main(cli: CliRepo):
    """Off `main`, `show` lists no branch changes, since they are measured against `main`."""
    fixture(cli)
    worktree = cli.root.parent / "plan-x"
    git(cli, "worktree", "add", str(worktree), "plan/x")
    os.chdir(worktree)
    try:
        assert "changed on " not in cli.run("show", "TASK-1").stdout
        assert Repo.open(worktree).branch_changes(TaskId.parse("TASK-1")) == []
    finally:
        os.chdir(cli.root)
