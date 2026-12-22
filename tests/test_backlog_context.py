import os
import subprocess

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


@pytest.fixture
def random_ids(cli: CliRepo):
    case = RandomIdsRepo(cli.tmp, cli.root, cli.config_home)
    case.cleanups = []
    case.set_up()
    yield case
    for function, args, kwargs in reversed(case.cleanups):
        function(*args, **kwargs)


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

    random_ids.run("add", "-s", "todo", "Idea", "-d", "Description.")

    assert list((worktree / "chitty/tasks").glob("TASK-*--idea.md"))
