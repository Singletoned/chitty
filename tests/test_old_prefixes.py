import subprocess
from pathlib import Path

import pytest

from chitty.config import load_repo_config
from tests.conftest import CliRepo


def test_new_tickets_start_at_one_after_prefix_change(cli: CliRepo):
    """After the prefix changes, numbering restarts at 1 under the new prefix, since its IDs cannot
    collide with the old ones.
    """
    for _ in range(3):
        cli.run("add", "-s", "todo", "Old", "-d", "Text.")
    config = cli.root / "chitty.toml"
    config.write_text(config.read_text().replace('prefix = "TASK"', 'prefix = "TK"'))

    for number in (1, 2):
        result = cli.run("add", "-s", "todo", "New", "-d", "Text.")
        assert f"TK-{number}" in result.stdout
    assert not (cli.root / ".git").exists()


@pytest.fixture
def old_prefixes_setup(cli: CliRepo):
    git(cli, "init", "--quiet", "-b", "main")
    git(cli, "config", "user.email", "test@example.com")
    git(cli, "config", "user.name", "Test")
    cli.run("add", "-s", "todo", "First", "-d", "First description.")
    cli.run("add", "-s", "todo", "Second", "-d", "Main description.")
    config = cli.root / "chitty.toml"
    config.write_text(
        config.read_text()
        .replace("autocommit = false", "autocommit = true")
        .replace('check = "true"', 'setup = "true"\ncheck = "true"')
    )
    (cli.root / ".gitignore").write_text(".worktrees/\n")
    git(cli, "add", "--all")
    git(cli, "commit", "--quiet", "-m", "base")
    text = config.read_text().split("[contexts.")[0]
    text = text.replace('default_context = "tasks"', 'prefix = "TK"\nold_prefixes = ["TASK"]')
    config.write_text(text)
    loaded = load_repo_config(cli.root)
    assert loaded.contexts["tasks"].prefix == "TK"
    assert loaded.contexts["tasks"].old_prefixes == ["TASK"]
    git(cli, "add", "chitty.toml")
    git(cli, "commit", "--quiet", "-m", "change prefix")


def git(cli: CliRepo, *args: str, cwd: Path | None = None) -> str:
    return subprocess.run(
        ["git", *args], cwd=cwd or cli.root, capture_output=True, text=True, check=True
    ).stdout


@pytest.mark.usefixtures("old_prefixes_setup")
def test_reads_old_ticket_branch(cli: CliRepo):
    """An old-prefix ID still finds the ticket's copy on its old `task-<n>` branch, so work started
    before a prefix change stays visible.
    """
    git(cli, "branch", "task-2")
    worktree = cli.root / ".worktrees/task-2"
    git(cli, "worktree", "add", "--quiet", str(worktree), "task-2")
    task = next((worktree / "chitty/tasks").glob("TASK-2--*.md"))
    task.write_text(task.read_text().replace("Main description.", "Branch description."))
    git(cli, "add", str(task), cwd=worktree)
    git(cli, "commit", "--quiet", "-m", "edit ticket", cwd=worktree)
    assert "Branch description." in cli.run("show", "TASK-2").stdout


@pytest.mark.usefixtures("old_prefixes_setup")
def test_references_and_dependencies(cli: CliRepo):
    """IDs with a prefix in `old_prefixes` still resolve in `show`, dependencies and promotion
    references, so changing the prefix breaks no links.
    """
    assert "First description." in cli.run("show", "TASK-1").stdout
    ticket = cli.json("add", "Planning", "-d", "See TASK-1.", "-s", "planning")["id"]
    cli.run("edit", ticket, "--depends-on", "TASK-1")
    result = cli.run("edit", ticket, "-s", "todo")
    assert "TASK-1 todo First" in result.stdout
