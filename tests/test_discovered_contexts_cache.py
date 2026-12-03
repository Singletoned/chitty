import shutil
import subprocess
from unittest.mock import patch

import pytest

from chitty.store import Repo
from tests.conftest import CliRepo


class DiscoveredContextsCacheRepo(CliRepo):
    def set_up(self) -> None:
        for args in (
            ("init", "-b", "main"),
            ("config", "user.name", "Test"),
            ("config", "user.email", "test@example.com"),
        ):
            subprocess.run(["git", *args], cwd=self.root, check=True, capture_output=True)
        self.run("add", "example", "--status", "backlog")
        subprocess.run(["git", "add", "."], cwd=self.root, check=True)
        subprocess.run(
            ["git", "commit", "-m", "fixture"], cwd=self.root, check=True, capture_output=True
        )


@pytest.fixture
def contexts(cli: CliRepo) -> DiscoveredContextsCacheRepo:
    case = DiscoveredContextsCacheRepo(cli.tmp, cli.root, cli.config_home)
    case.set_up()
    return case


def test_cached(contexts: DiscoveredContextsCacheRepo):
    """A second `discovered_contexts` call reuses the result without reading git refs again, since
    it runs on many commands.
    """
    repo = Repo.open(contexts.root)
    first = repo.discovered_contexts()
    with patch.object(repo, "_ref_files", wraps=repo._ref_files) as wrapped:
        assert first == repo.discovered_contexts()
        assert wrapped.call_count == 0


def test_invalidate_per_instance(contexts: DiscoveredContextsCacheRepo):
    """`_invalidate` clears only its own repo's cache, so one store's write does not affect another
    store's view.
    """
    a = Repo.open(contexts.root)
    b = Repo.open(contexts.root)
    a.discovered_contexts()
    b.discovered_contexts()
    extra = contexts.root / "chitty/extra"
    extra.mkdir()
    shutil.copy(
        next((contexts.root / "chitty/tasks").glob("*.md")),
        extra / "EXTRA-1--x.md",
    )
    a._invalidate()
    assert "extra" in [c.name for c in a.discovered_contexts()]
    assert "extra" not in [c.name for c in b.discovered_contexts()]


def test_returned_list_is_independent(contexts: DiscoveredContextsCacheRepo):
    """Callers get a copy of the cached list, so changing it cannot corrupt the cache."""
    repo = Repo.open(contexts.root)
    expected = repo.discovered_contexts()
    repo.discovered_contexts().clear()
    assert expected == repo.discovered_contexts()
