import os
import re
import shutil
import subprocess
from pathlib import Path
from unittest.mock import patch

import pytest
from click.testing import CliRunner

from chitty import config, git
from chitty.cli import cli
from chitty.errors import ChittyError
from tests.conftest import RepoDirs


def test_require_clean_reports_missing_git_and_preserves_missing_cwd(repo: RepoDirs):
    """`require_clean` turns a missing `git` into a `ChittyError` naming `PATH`, but leaves a
    missing directory as `FileNotFoundError`, so each error points at its real cause.
    """
    empty_path = repo.tmp / "empty-path"
    empty_path.mkdir()
    with patch.dict(os.environ, {"PATH": str(empty_path)}):
        with pytest.raises(ChittyError, match=r"git.*PATH") as caught:
            git.require_clean(repo.root)
        assert isinstance(caught.value.__cause__, FileNotFoundError)
        with pytest.raises(FileNotFoundError):
            git.require_clean(repo.root / "missing")


def test_init_autocommit_reports_missing_git_without_traceback(
    repo: RepoDirs, subtests: pytest.Subtests
):
    """`chitty init --autocommit` without `git` exits with a plain error naming `PATH` and changes
    no files, in plain directories and repositories alike.
    """
    empty_path = repo.tmp / "empty-path"
    empty_path.mkdir()
    for name in ("plain", "repository"):
        with subtests.test(directory=name):
            root = repo.tmp / name
            root.mkdir()
            if name == "repository":
                subprocess.run(["git", "init", str(root)], check=True, capture_output=True)
            (root / "existing").write_text("unchanged")
            before = {
                p.relative_to(root): p.read_bytes() if p.is_file() else None
                for p in root.rglob("*")
            }
            previous = Path.cwd()
            try:
                os.chdir(root)
                result = CliRunner().invoke(
                    cli, ["init", "--autocommit"], env={"PATH": str(empty_path)}
                )
            finally:
                os.chdir(previous)
            assert isinstance(result.exception, SystemExit)
            assert isinstance(result.exception, SystemExit)
            assert result.exception.code == 1
            assert "git" in result.output
            assert "PATH" in result.output
            assert "Traceback" not in result.output
            after = {
                p.relative_to(root): p.read_bytes() if p.is_file() else None
                for p in root.rglob("*")
            }
            assert before == after


def test_commands_match_with_and_without_git(repo: RepoDirs, subtests: pytest.Subtests):
    """Everyday commands outside a repository give the same output and files with or without `git`
    on `PATH`, so Chitty works without git.
    """
    assert not git.is_repository(repo.root)
    added = CliRunner().invoke(
        cli,
        ["add", "Sample", "-d", "Description"],
        env={"CHITTY_ROOT": str(repo.root), "CHITTY_ACTOR": "test"},
    )
    assert added.exit_code == 0, added.output
    empty_path = repo.tmp / "empty-path"
    empty_path.mkdir()
    cases = (
        ("list",),
        ("show", "TASK-1"),
        ("path", "TASK-1"),
        ("next",),
        ("edit", "TASK-1", "-s", "planning"),
        ("note", "TASK-1", "x"),
        ("check",),
        ("move", "TASK-1", "human"),
        ("archive",),
    )
    for index, args in enumerate(cases):
        with subtests.test(command=args):
            outputs = []
            snapshots = []
            for label, path in (("git", os.environ["PATH"]), ("no-git", str(empty_path))):
                root = repo.tmp / f"{label}-{index}"
                shutil.copytree(repo.root, root)
                invocation_env = {
                    "CHITTY_ROOT": str(root),
                    "PATH": path,
                    "CHITTY_ACTOR": "test",
                }
                if args[0] == "archive":
                    moved = CliRunner().invoke(
                        cli,
                        ["move", "TASK-1", "human"],
                        env=invocation_env,
                    )
                    assert moved.exit_code == 0, moved.output
                    moved_id = re.search(r"HUMAN-\d+", moved.output)
                    if moved_id is None:
                        pytest.fail(f"move output did not include the new ID: {moved.output}")
                    command_args = ["archive", moved_id.group()]
                else:
                    command_args = list(args)
                config.git_common_dir.cache_clear()
                result = CliRunner().invoke(cli, command_args, env=invocation_env)
                assert result.exit_code == 0, result.output
                outputs.append(result.output.replace(str(root), "<ROOT>"))
                files = {}
                for file_path in sorted(root.rglob("*")):
                    if file_path.is_file():
                        relative = file_path.relative_to(root).as_posix()
                        contents = file_path.read_text()
                        contents = re.sub(
                            r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z",
                            "<TIMESTAMP>",
                            contents,
                        )
                        files[relative] = contents
                snapshots.append(files)
            assert outputs[0] == outputs[1]
            assert snapshots[0] == snapshots[1]


def test_helpers_return_empty_answers_without_git_outside_repository(repo: RepoDirs):
    """Outside a repository, the git helpers return empty answers when `git` is missing rather than
    failing, so commands still run.
    """
    empty_path = repo.tmp / "empty-path"
    empty_path.mkdir()
    with patch.dict(os.environ, {"PATH": str(empty_path)}):
        config.git_common_dir.cache_clear()
        assert git.dirty_paths(repo.root, Path("chitty")) == set()
        assert git.current_branch(repo.root) is None
        assert config.git_common_dir(repo.root) is None


def test_dirty_paths_surfaces_git_failure_inside_repository(repo: RepoDirs):
    """Inside a repository, `dirty_paths` raises git's error for a corrupt index rather than
    reporting a clean tree.
    """
    subprocess.run(["git", "init", str(repo.root)], check=True, capture_output=True)
    (repo.root / ".git" / "index").write_text("garbage")
    with pytest.raises(ChittyError, match="index file smaller than expected"):
        git.dirty_paths(repo.root, Path("chitty"))
