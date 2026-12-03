import itertools
import shutil
import subprocess
from pathlib import Path

import pytest
from click.testing import CliRunner

from chitty.cli import cli
from chitty.config import CHITTY_VERSION
from chitty.model import ChittyError
from chitty.store import Repo
from tests.conftest import RepoDirs

SETUP_FILES = ("chitty.toml", "pyproject.toml", "AGENTS.md", ".gitignore")
EDIT = "\n# local edit\n"


@pytest.fixture
def root(repo: RepoDirs, monkeypatch: pytest.MonkeyPatch) -> Path:
    monkeypatch.setenv("CHITTY_ACTOR", "test-agent")
    monkeypatch.chdir(repo.root)
    return repo.root


def git(root: Path, *args):
    return subprocess.run(
        ["git", *args], cwd=root, check=True, capture_output=True, text=True
    ).stdout


def run_cli(*args):
    result = CliRunner().invoke(cli, args, catch_exceptions=False)
    assert result.exit_code == 0, result.output
    return result


def setup_repo(root: Path, tracked_pyproject):
    (root / "chitty.toml").unlink()
    git(root, "init", "-q", "-b", "main")
    git(root, "config", "user.name", "Test")
    git(root, "config", "user.email", "test@example.com")
    if tracked_pyproject:
        (root / "pyproject.toml").write_text('[project]\nname = "x"\n')
        git(root, "add", "pyproject.toml")
        git(root, "commit", "-qm", "project")
    else:
        git(root, "commit", "--allow-empty", "-qm", "initial")
    run_cli("init", "--autocommit")
    config = root / "chitty.toml"
    config.write_text(
        config.read_text().replace(
            f'chitty_version = "{CHITTY_VERSION}"', 'chitty_version = "0.0.0"'
        )
    )
    git(root, "add", "chitty.toml")
    git(root, "commit", "-qm", "stale setup")


def count(root: Path):
    return int(git(root, "rev-list", "--count", "HEAD"))


def warning(names):
    return (
        "warning: repository setup files have uncommitted changes: "
        + ", ".join(names)
        + "; skipping repository setup upgrade until they are committed or stashed"
    )


def test_nonempty_subsets(repo: RepoDirs, root: Path, monkeypatch: pytest.MonkeyPatch, subtests):
    """Any uncommitted setup file skips the automatic setup upgrade with a warning naming it, while
    the command's own commit still happens and the edits are kept.
    """
    for size in range(1, len(SETUP_FILES) + 1):
        for names in itertools.combinations(SETUP_FILES, size):
            with subtests.test(names=names):
                # Each subset has a fresh repository, including its Git history.
                if (root / ".git").exists():
                    monkeypatch.chdir(repo.tmp)
                    shutil.rmtree(root)
                    root.mkdir()
                    monkeypatch.chdir(root)
                    (root / "chitty.toml").touch()
                setup_repo(root, True)
                for name in names:
                    path = root / name
                    path.write_text(path.read_text() + EDIT)
                before = count(root)
                result = run_cli("add", "T", "-d", "x")
                assert warning(names) in result.stderr
                assert count(root) - before == 1
                assert set(git(root, "status", "--porcelain").splitlines()) == {
                    f" M {name}" for name in names
                }
                for name in names:
                    assert (root / name).read_text().endswith(EDIT)


def test_untracked_pyproject(root: Path):
    """An untracked `pyproject.toml` also skips the setup upgrade, so it is never committed by
    accident.
    """
    setup_repo(root, False)
    (root / "pyproject.toml").write_text('[project]\nname = "x"\n')
    before = count(root)
    result = run_cli("add", "T", "-d", "x")
    assert warning(("pyproject.toml",)) in result.stderr
    assert count(root) - before == 1
    assert git(root, "status", "--porcelain") == "?? pyproject.toml\n"


def test_clean_setup_upgrades(root: Path):
    """With clean setup files, a stale setup is upgraded in its own commit."""
    setup_repo(root, True)
    before = count(root)
    run_cli("add", "T", "-d", "x")
    assert count(root) - before == 2
    assert git(root, "status", "--porcelain") == ""


def test_unrelated_dirty_file_does_not_block_upgrade(root: Path):
    """An unrelated uncommitted file neither blocks the setup upgrade nor ends up in its commit."""
    setup_repo(root, True)
    notes = root / "NOTES.md"
    notes.write_text("original\n")
    git(root, "add", "NOTES.md")
    git(root, "commit", "-qm", "notes")
    notes.write_text("changed\n")
    before = count(root)
    run_cli("add", "T", "-d", "x")
    assert count(root) - before == 2
    assert "NOTES.md" not in git(root, "show", "--format=", "--name-only", "HEAD^")
    assert git(root, "status", "--porcelain") == " M NOTES.md\n"


def test_refresh_setup_refuses_dirty_agents(root: Path):
    """`refresh_setup` refuses a dirty `AGENTS.md` with an error naming it, so a person's edits are
    never overwritten.
    """
    setup_repo(root, True)
    agents = root / "AGENTS.md"
    agents.write_text(agents.read_text() + EDIT)
    with pytest.raises(ChittyError) as raised:
        Repo.open(root).refresh_setup()
    assert (
        str(raised.value) == "repository setup files have uncommitted changes; "
        "commit or stash these first: AGENTS.md"
    )
