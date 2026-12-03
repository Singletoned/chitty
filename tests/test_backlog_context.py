import os
import subprocess
from unittest import mock

import pytest

from tests.conftest import CliRepo

BACKLOG = '\n[contexts.backlog]\nprefix = "BACKLOG"\nrandom_ids = true\n'


class RandomIdsRepo(CliRepo):
    cleanups: list

    def add_cleanup(self, function, *args, **kwargs) -> None:
        self.cleanups.append((function, args, kwargs))

    def set_up(self) -> None:
        config = self.root / "chitty.toml"
        config.write_text(config.read_text() + BACKLOG)

    def default_to(self, context: str) -> None:
        config = self.root / "chitty.toml"
        text = config.read_text()
        old = 'default_context = "tasks"' if context == "backlog" else 'default_context = "backlog"'
        config.write_text(text.replace(old, f'default_context = "{context}"'))

    def add_backlog(self, *numbers: int, exit_code: int = 0):
        self.default_to("backlog")
        with mock.patch("chitty.store._random_number", side_effect=numbers) as patched:
            args = ["add", "Idea", "-s", "backlog"]
            result = self.run(*args, exit_code=exit_code)
        return result, patched


@pytest.fixture
def random_ids(cli: CliRepo):
    case = RandomIdsRepo(cli.tmp, cli.root, cli.config_home)
    case.cleanups = []
    case.set_up()
    yield case
    for function, args, kwargs in reversed(case.cleanups):
        function(*args, **kwargs)


def test_add_gives_a_random_number(random_ids: RandomIdsRepo):
    """A `random_ids` context gets a random ticket number while other contexts stay sequential, so
    parallel backlog adds rarely collide.
    """
    result, _ = random_ids.add_backlog(48213907)
    assert "BACKLOG-48213907" in result.stdout
    assert (random_ids.root / "chitty/backlog/BACKLOG-48213907--idea.md").exists()
    random_ids.run("check")


def test_plain_add_in_a_linked_worktree_uses_default_context(random_ids: RandomIdsRepo):
    """A plain `add` in a linked worktree goes to the default context, not a `random_ids` one."""
    git = ["git", "-C", str(random_ids.root)]
    subprocess.run([*git, "init", "--quiet", "-b", "main"], check=True)
    subprocess.run([*git, "config", "user.email", "test@example.com"], check=True)
    subprocess.run([*git, "config", "user.name", "Test"], check=True)
    subprocess.run([*git, "add", "--all"], check=True)
    subprocess.run([*git, "commit", "--quiet", "-m", "setup"], check=True)
    worktree = random_ids.tmp / "worktree"
    subprocess.run([*git, "worktree", "add", "--quiet", "-b", "worker", str(worktree)], check=True)
    random_ids.add_cleanup(
        subprocess.run,
        [*git, "worktree", "remove", "--force", str(worktree)],
        check=True,
    )
    os.chdir(worktree)

    random_ids.run("add", "Idea", "-d", "Description.")

    assert list((worktree / "chitty/tasks").glob("TASK-*--idea.md"))


def test_retries_a_number_already_used(random_ids: RandomIdsRepo):
    """A random number already in use is redrawn, so two tickets never share an ID."""
    random_ids.add_backlog(48213907)
    result, patched = random_ids.add_backlog(48213907, 12345678)
    assert "BACKLOG-12345678" in result.stdout
    assert patched.call_count == 2


def test_retries_a_number_used_only_on_another_branch(random_ids: RandomIdsRepo):
    """A random number is accepted when only another branch uses it, matching how branch ticket
    copies are resolved.
    """
    git = ["git", "-C", str(random_ids.root)]
    subprocess.run([*git, "init", "--quiet", "-b", "main"], check=True)
    subprocess.run([*git, "config", "user.email", "test@example.com"], check=True)
    subprocess.run([*git, "config", "user.name", "Test"], check=True)
    subprocess.run([*git, "add", "--all"], check=True)
    subprocess.run([*git, "commit", "--quiet", "-m", "setup"], check=True)
    subprocess.run([*git, "switch", "--quiet", "-c", "other"], check=True)
    random_ids.add_backlog(55555555)
    subprocess.run([*git, "add", "--all"], check=True)
    subprocess.run([*git, "commit", "--quiet", "-m", "branch idea"], check=True)
    subprocess.run([*git, "switch", "--quiet", "main"], check=True)
    assert not (random_ids.root / "chitty/backlog/BACKLOG-55555555--idea.md").exists()

    result, patched = random_ids.add_backlog(55555555)
    assert "BACKLOG-55555555" in result.stdout
    assert patched.call_count == 1


def test_raises_when_no_number_is_free(random_ids: RandomIdsRepo):
    """When every draw is taken, `add` fails with a clear error instead of looping forever."""
    random_ids.add_backlog(48213907)
    with mock.patch("chitty.store._random_number", return_value=48213907):
        result = random_ids.run("add", "Idea", "-s", "backlog", exit_code=1)
    assert "no unused random number in context 'backlog'" in result.stderr


def test_todo_add_is_backlog_and_edit_cannot_promote_it(random_ids: RandomIdsRepo):
    """Backlog tickets always start as `backlog`, and `edit` cannot promote them; the error points
    to `chitty move`, so assessment goes through one route.
    """
    result, _ = random_ids.add_backlog(48213907)
    task_id = result.stdout.split()[1]
    with mock.patch("chitty.store._random_number", return_value=12345678):
        added = random_ids.run("add", "Needs assessment", "-s", "todo")
    assert "BACKLOG-12345678" in added.stdout
    task = random_ids.json("show", "BACKLOG-12345678")
    assert task["status"] == "backlog"
    assert task["description"] == "This ticket needs refining."
    refused = random_ids.run("edit", task_id, "-s", "todo", exit_code=1)
    assert f"chitty move {task_id} tasks" in refused.stderr


def test_move_into_backlog_sets_status(random_ids: RandomIdsRepo):
    """Moving a ticket into the backlog sets status `backlog` and records it in history."""
    random_ids.run("add", "Needs assessment", "-d", "Description.")
    with mock.patch("chitty.store._random_number", return_value=12345678):
        random_ids.run("move", "TASK-1", "backlog")
    task = random_ids.json("show", "BACKLOG-12345678")
    assert task["status"] == "backlog"
    assert "→ backlog" in task["history"]


def test_move_to_tasks_promotes_backlog_and_rewrites_references(random_ids: RandomIdsRepo):
    """Moving a backlog ticket to `tasks` gives it a sequential ID and rewrites dependents, so
    references never dangle.
    """
    git = ["git", "-C", str(random_ids.root)]
    subprocess.run([*git, "init", "--quiet", "-b", "main"], check=True)
    subprocess.run([*git, "config", "user.email", "test@example.com"], check=True)
    subprocess.run([*git, "config", "user.name", "Test"], check=True)
    random_ids.default_to("backlog")
    with mock.patch("chitty.store._random_number", return_value=48213907):
        random_ids.run("add", "Needs assessment", "-s", "todo")
    random_ids.default_to("tasks")
    random_ids.run("add", "Dependent", "-d", "Description.", "--depends-on", "BACKLOG-48213907")
    subprocess.run([*git, "add", "--all"], check=True)
    subprocess.run([*git, "commit", "--quiet", "-m", "tickets"], check=True)

    moved = random_ids.json("move", "BACKLOG-48213907", "tasks")
    assert (moved["id"], moved["title"], moved["status"]) == (
        "TASK-2",
        "Needs assessment",
        "backlog",
    )
    dependent = random_ids.json("show", "TASK-1")
    assert dependent["depends_on"] == ["TASK-2"]
