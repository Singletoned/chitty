import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path

import pytest
from click.testing import CliRunner

from chitty import git
from chitty.cli import cli
from chitty.config import CHITTY_VERSION
from tests.conftest import RepoDirs
from tests.support import CONFIG


def invoke(root, path, *args):
    return CliRunner().invoke(
        cli,
        list(args),
        env={"CHITTY_ROOT": str(root), "PATH": str(path), "CHITTY_ACTOR": "test-agent"},
    )


def files(root):
    return {
        str(path.relative_to(root)): path.read_bytes()
        for path in root.rglob("*")
        if path.is_file() and ".git" not in path.relative_to(root).parts
    }


@dataclass
class Seeded:
    tmp: Path
    root: Path
    git_dir: Path


@pytest.fixture
def seeded(repo: RepoDirs) -> Seeded:
    git_path = shutil.which("git")
    if git_path is None:
        raise AssertionError("git executable is required for this test")
    git_dir = Path(git_path).parent
    root = repo.tmp / "other-writes"
    root.mkdir()
    (root / "chitty.toml").write_text(CONFIG)
    result = invoke(root, git_dir, "add", "Seed", "-d", "x")
    assert result.exit_code == 0, result.output
    config = root / "chitty.toml"
    config.write_text(config.read_text().replace("autocommit = false", "autocommit = true"))
    return Seeded(repo.tmp, root, git_dir)


def assert_refused(seeded: Seeded, *args):
    before = files(seeded.root)
    result = invoke(seeded.root, seeded.git_dir, *args)
    assert result.exit_code != 0, result.output
    assert "Traceback" not in result.output
    assert "autocommit" in result.output
    assert "git init" in result.output
    assert files(seeded.root) == before


def test_move_refused(seeded: Seeded):
    """With autocommit on outside a Git repository, `move` refuses without touching files and says
    to run `git init`.
    """
    assert_refused(seeded, "move", "TASK-1", "human")


def test_fix_refused(seeded: Seeded):
    """With autocommit on outside a Git repository, `fix` refuses without touching files and says to
    run `git init`.
    """
    assert_refused(seeded, "fix")


def test_show_succeeds(seeded: Seeded):
    """`show` still works outside a Git repository with autocommit on, since reads need
    no commit.
    """
    result = invoke(seeded.root, seeded.git_dir, "show", "TASK-1")
    assert result.exit_code == 0, result.output


def test_list_succeeds(seeded: Seeded):
    """`list` still works outside a Git repository with autocommit on, since reads need
    no commit.
    """
    result = invoke(seeded.root, seeded.git_dir, "list")
    assert result.exit_code == 0, result.output


def test_stale_setup_refused(seeded: Seeded):
    """A stale setup outside a Git repository refuses the write rather than upgrading files it
    cannot commit.
    """
    config = seeded.root / "chitty.toml"
    config.write_text(config.read_text().replace(CHITTY_VERSION, "0.0.1"))
    assert_refused(seeded, "add", "Other", "-d", "x")


def test_write_prerequisite_grid(seeded: Seeded, subtests: pytest.Subtests):
    """Writes succeed only when their Git prerequisites hold, across autocommit, `git` on `PATH` and
    repository state; refusals change no file and explain why.
    """
    git_path = shutil.which("git")
    if git_path is None:
        raise AssertionError("git executable is required for this test")
    path = Path(git_path).parent
    cases = (
        ("add", ("add", "Example", "-d", "Description")),
        ("edit", ("edit", "TASK-1", "-s", "planning")),
        ("note", ("note", "TASK-1", "x")),
    )
    for command, args in cases:
        for autocommit in (False, True):
            for has_git in (False, True):
                for initialized in (False, True):
                    with subtests.test(
                        command=command,
                        autocommit=autocommit,
                        has_git=has_git,
                        initialized=initialized,
                    ):
                        root = seeded.tmp / f"{command}-{autocommit}-{has_git}-{initialized}"
                        root.mkdir()
                        (root / "chitty.toml").write_text(CONFIG)
                        baseline = invoke(root, path, "add", "Seed", "-d", "x")
                        assert baseline.exit_code == 0, baseline.output
                        if initialized:
                            subprocess.run([git_path, "init", "--quiet", str(root)], check=True)
                            subprocess.run(
                                [
                                    git_path,
                                    "-C",
                                    str(root),
                                    "config",
                                    "user.email",
                                    "test@example.com",
                                ],
                                check=True,
                            )
                            subprocess.run(
                                [git_path, "-C", str(root), "config", "user.name", "Test"],
                                check=True,
                            )
                        else:
                            assert not git.is_repository(root)
                        config = root / "chitty.toml"
                        config.write_text(
                            config.read_text().replace(
                                "autocommit = false", f"autocommit = {str(autocommit).lower()}"
                            )
                        )
                        before = files(root)
                        command_path = path if has_git else seeded.tmp / "empty-path"
                        command_path.mkdir(exist_ok=True)
                        result = invoke(root, command_path, *args)
                        should_succeed = (not autocommit and (not initialized or has_git)) or (
                            autocommit and initialized and has_git
                        )
                        if should_succeed:
                            assert result.exit_code == 0, result.output
                            if autocommit:
                                subject = subprocess.run(
                                    [git_path, "-C", str(root), "log", "-1", "--format=%s"],
                                    check=True,
                                    capture_output=True,
                                    text=True,
                                ).stdout
                                assert subject.startswith("chitty:"), subject
                                changed = subprocess.run(
                                    [
                                        git_path,
                                        "-C",
                                        str(root),
                                        "show",
                                        "--format=",
                                        "--name-only",
                                        "HEAD",
                                    ],
                                    check=True,
                                    capture_output=True,
                                    text=True,
                                ).stdout.splitlines()
                                ticket_id = "TASK-2" if command == "add" else "TASK-1"
                                ticket = next(root.glob(f"chitty/tasks/{ticket_id}--*.md"))
                                assert str(ticket.relative_to(root)) in changed
                        else:
                            assert result.exit_code != 0, result.output
                            assert "Traceback" not in result.output
                            if autocommit:
                                assert "autocommit" in result.output
                            if autocommit and not has_git:
                                assert "PATH" in result.output
                            elif autocommit:
                                assert "git init" in result.output
                            else:
                                assert "`git` is unavailable on PATH" in result.output
                            assert files(root) == before
