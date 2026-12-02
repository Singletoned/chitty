import pytest
from click.testing import CliRunner

from chitty.cli import cli
from chitty.errors import ChittyError, ProvisionalOffMain
from chitty.store import Repo
from tests.conftest import RepoDirs
from tests.support import commit_all, git, init_git, ticket_file


@pytest.fixture(autouse=True)
def provisional_without_version(repo: RepoDirs) -> None:
    """A provisional ticket in a repository whose config records no Chitty version."""
    init_git(repo.root)
    ticket_file(repo.root, "tasks", "TASK-AAAAAA", provisional=True)
    commit_all(repo.root)
    config = repo.root / "chitty.toml"
    config.write_text(
        "".join(
            line
            for line in config.read_text().splitlines(keepends=True)
            if not line.startswith("chitty_version")
        )
    )
    commit_all(repo.root)


def snapshot(repo: RepoDirs):
    return (
        git(repo.root, "rev-parse", "HEAD"),
        (repo.root / ".git/index").read_bytes(),
        {p: p.read_bytes() for p in (repo.root / "chitty").rglob("*.md")},
        (repo.root / "chitty.toml").read_bytes(),
    )


def check_error(repo: RepoDirs, expected, *parts):
    before = snapshot(repo)
    with pytest.raises(expected) as caught:
        Repo.open(repo.root)._plan_provisional_renumbering(None)
    for part in parts:
        assert str(part) in str(caught.value)
    assert before == snapshot(repo)
    return str(caught.value)


def stale_feature(repo: RepoDirs):
    git(repo.root, "branch", "feature")
    (repo.root / "advance").write_text("advance")
    commit_all(repo.root)
    git(repo.root, "switch", "feature")


def test_feature(repo: RepoDirs):
    stale_feature(repo)
    check_error(repo, ProvisionalOffMain, "feature", "rebase onto main first")


def test_unique_numbered_ticket_on_feature_branch(repo: RepoDirs, monkeypatch: pytest.MonkeyPatch):
    path = ticket_file(repo.root, "tasks", "TASK-1")
    commit_all(repo.root)
    stale_feature(repo)
    before = snapshot(repo)
    monkeypatch.chdir(repo.root)
    result = CliRunner().invoke(cli, ["renumber", str(path)])
    assert result.exit_code == 1, result.output
    assert "rebase onto main first" in result.output
    assert before == snapshot(repo)


def test_detached(repo: RepoDirs):
    stale_feature(repo)
    git(repo.root, "checkout", "--detach")
    check_error(repo, ProvisionalOffMain, "detached HEAD", "rebase onto main first")


def test_malformed(repo: RepoDirs):
    path = repo.root / "chitty/tasks/TASK-BAAAAA--bad.md"
    path.write_text("not a ticket")
    commit_all(repo.root)
    assert check_error(repo, ChittyError, path).startswith(str(path))


def test_duplicate(repo: RepoDirs):
    first = repo.root / "chitty/tasks/TASK-AAAAAA--example.md"
    second = ticket_file(repo.root, "tasks/archive", "TASK-AAAAAA", provisional=True)
    commit_all(repo.root)
    check_error(repo, ChittyError, first, second)
