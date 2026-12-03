import json
import os

from tests import support
from tests.conftest import CliRepo


def git(cli: CliRepo, *args: str) -> str:
    return support.git(cli.root, *args)


def init_git(cli: CliRepo) -> None:
    support.init_git(cli.root)


def commit(cli: CliRepo) -> None:
    support.commit_all(cli.root)


def fixture(cli: CliRepo):
    init_git(cli)
    for number in range(1, 4):
        path = cli.root / f"chitty/tasks/TASK-{number}--example.md"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(
            f"---\ntitle: A rather long title for ticket {number}\n"
            "status: todo\ncreated: 2026-01-01\n---\n\n## Description\n\nFixture.\n"
        )
    commit(cli)
    git(cli, "switch", "-c", "plan/x")
    path = cli.root / "chitty/tasks/TASK-1--example.md"
    path.write_text(path.read_text().replace("status: todo", "status: doing"))
    commit(cli)
    git(cli, "switch", "main")
    git(cli, "switch", "-c", "plan/y")
    (cli.root / "chitty/tasks/TASK-3--example.md").unlink()
    commit(cli)
    git(cli, "switch", "main")


def test_legacy_parent_branches(cli: CliRepo):
    init_git(cli)
    for number in (1, 2):
        path = cli.root / f"chitty/tasks/TASK-{number}--example.md"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(
            "---\ntitle: Example\nstatus: todo\ncreated: 2026-01-01\n---\n"
            "\n## Description\n\nFixture.\n"
        )
    commit(cli)
    for branch, number in (("task-1", 1), ("plan/x", 2)):
        git(cli, "switch", "-c", branch, "main")
        path = cli.root / f"chitty/tasks/TASK-{number}--example.md"
        path.write_text(path.read_text().replace("title:", "parent: TASK-3\ntitle:", 1))
        commit(cli)
    git(cli, "switch", "main")
    output = cli.run("list", "--all").stdout
    assert "TASK-1" in output and "TASK-2" in output
    for number in (1, 2):
        assert f"TASK-{number}" in cli.run("show", f"TASK-{number}").stdout
    worktree = cli.root.parent / "legacy-parent-worktree"
    git(cli, "worktree", "add", str(worktree), "task-1")
    os.chdir(worktree)
    try:
        cli.run("edit", "TASK-1", "--note", "Edited")
        text = (worktree / "chitty/tasks/TASK-1--example.md").read_text()
        assert "epic:TASK-3" in text
        assert "parent:" not in text
    finally:
        os.chdir(cli.root)


def test_text_json_and_worktree(cli: CliRepo):
    """`chitty list` marks tickets changed or deleted on another branch with 🌿 in text
    and `changed_on` in JSON, but not inside that branch's own worktree.
    """
    fixture(cli)
    lines = cli.run("list").stdout.splitlines()
    for number in (1, 3):
        assert next(line for line in lines if f"TASK-{number}" in line).endswith("🌿")
    assert not next(line for line in lines if "TASK-2" in line).endswith("🌿")
    items = {item["id"]: item for item in json.loads(cli.run("list", "--json").stdout)}
    for number in (1, 2, 3):
        shown = json.loads(cli.run("show", f"TASK-{number}", "--json").stdout)
        assert items[f"TASK-{number}"]["changed_on"] == shown["changed_on"]
    assert items["TASK-3"]["changed_on"] == [{"branch": "plan/y", "status": None}]
    worktree = cli.root.parent / "plan-x-list"
    git(cli, "worktree", "add", str(worktree), "plan/x")
    os.chdir(worktree)
    try:
        assert "🌿" not in cli.run("list").stdout
    finally:
        os.chdir(cli.root)


def test_narrow_width_preserves_marker(cli: CliRepo):
    """A narrow `list_width` cuts the title, not the 🌿 marker, so branch changes stay
    visible.
    """
    fixture(cli)
    config = cli.root / "chitty.toml"
    config.write_text(config.read_text().replace("format = 1", "format = 1\nlist_width = 35"))
    line = next(line for line in cli.run("list").stdout.splitlines() if "TASK-1" in line)
    assert line.endswith("🌿")
    assert "A rather long title for ticket 1" not in line
