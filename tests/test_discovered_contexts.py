import shutil
import subprocess

import pytest

from chitty.store import Repo
from tests.conftest import CliRepo


class DiscoveredContextsRepo(CliRepo):
    def set_up(self) -> None:
        config = self.root / "chitty.toml"
        config.write_text(
            config.read_text().replace('\n[contexts.human]\nprefix = "HUMAN"\n', "\n")
        )
        self.git("init", "--quiet", "-b", "main")
        self.git("config", "user.email", "test@example.com")
        self.git("config", "user.name", "Test")
        self.git("add", "chitty.toml")
        self.git("commit", "--quiet", "-m", "setup")

    def git(self, *args):
        subprocess.run(
            ["git", *args],
            cwd=self.root,
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )

    def commit_file(self, path, content="---\ntitle: x\nstatus: todo\ncreated: 2026-11-11\n---\n"):
        file = self.root / path
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text(content)
        self.git("add", path)
        self.git("commit", "--quiet", "-m", "ticket")

    def names(self):
        return {context.name for context in Repo.open(self.root).discovered_contexts()}


@pytest.fixture
def contexts_repo(cli: CliRepo) -> DiscoveredContextsRepo:
    case = DiscoveredContextsRepo(cli.tmp, cli.root, cli.config_home)
    case.set_up()
    return case


def test_main_tip_directory(contexts_repo: DiscoveredContextsRepo):
    """A context folder committed on `main` is found even when missing from the checkout, so its
    tickets stay reachable.
    """
    contexts_repo.commit_file("chitty/other/TASK-3--x.md")
    shutil.rmtree(contexts_repo.root / "chitty/other")
    assert contexts_repo.names() == {"tasks", "other"}


def test_ticket_branch_own_file(contexts_repo: DiscoveredContextsRepo):
    """A ticket branch's own ticket in a new folder makes that context known on `main`, so the
    ticket can be found before it lands.
    """
    contexts_repo.git("switch", "--quiet", "-c", "task-5")
    contexts_repo.commit_file("chitty/fifth/TASK-5--x.md")
    contexts_repo.git("switch", "--quiet", "main")
    assert contexts_repo.names() == {"tasks", "fifth"}


def test_ticket_branch_other_file(contexts_repo: DiscoveredContextsRepo):
    """A ticket branch adding some other ticket's file does not create a context, so stray files
    cannot invent contexts.
    """
    contexts_repo.git("switch", "--quiet", "-c", "task-6")
    contexts_repo.commit_file("chitty/sixth/TASK-9--y.md")
    contexts_repo.git("switch", "--quiet", "main")
    assert contexts_repo.names() == {"tasks"}


def test_unrelated_branch(contexts_repo: DiscoveredContextsRepo):
    """Folders on branches that are not ticket branches are ignored, so feature work cannot invent
    contexts.
    """
    contexts_repo.git("switch", "--quiet", "-c", "feature")
    contexts_repo.commit_file("chitty/feat/TASK-7--z.md")
    contexts_repo.git("switch", "--quiet", "main")
    assert contexts_repo.names() == {"tasks"}


def test_does_not_read_history_or_parse_tickets(contexts_repo: DiscoveredContextsRepo):
    """Discovery looks only at folder names on branch tips, never history or ticket contents, so it
    stays fast and survives malformed tickets.
    """
    contexts_repo.commit_file("chitty/tasks/TASK-1--x.md")
    contexts_repo.git("switch", "--quiet", "-c", "task-1")
    contexts_repo.commit_file("chitty/tasks/TASK-1--x.md", "branch edit")
    contexts_repo.git("switch", "--quiet", "main")
    contexts_repo.commit_file("chitty/tasks/TASK-1--x.md", "main edit")
    contexts_repo.commit_file("chitty/tasks/TASK-2--x.md", "malformed")
    contexts_repo.commit_file("chitty/other/TASK-3--x.md")
    assert contexts_repo.names() == {"tasks", "other"}
