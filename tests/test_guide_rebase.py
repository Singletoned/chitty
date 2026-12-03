import os
import subprocess
from pathlib import Path

import pytest
from click.testing import CliRunner

from chitty.cli import cli
from chitty.errors import ChittyError
from chitty.store import guide


def git(root: Path, *args: str) -> None:
    subprocess.run(["git", *args], cwd=root, check=True, capture_output=True)


def repository(factory: pytest.TempPathFactory, backend: str) -> Path:
    root = factory.mktemp("repo")
    git(root, "init", "--quiet", "-b", "main")
    git(root, "config", "user.email", "test@example.com")
    git(root, "config", "user.name", "Test")
    (root / "conflict.txt").write_text("base\n")
    git(root, "add", ".")
    git(root, "commit", "--quiet", "-m", "base")
    git(root, "checkout", "--quiet", "-b", "topic")
    (root / "conflict.txt").write_text("topic\n")
    git(root, "commit", "--quiet", "-am", "topic")
    git(root, "checkout", "--quiet", "main")
    (root / "conflict.txt").write_text("main\n")
    git(root, "commit", "--quiet", "-am", "main")
    git(root, "checkout", "--quiet", "topic")
    args = ["rebase"] + (["--apply"] if backend == "rebase-apply" else []) + ["main"]
    result = subprocess.run(["git", *args], check=False, cwd=root, capture_output=True)
    assert result.returncode != 0
    return root


def test_help_names_the_rebase_guide():
    """`chitty guide --help` lists the rebase guide and its optional ticket ID, so agents can find
    it.
    """
    help_result = CliRunner().invoke(cli, ["guide", "--help"], catch_exceptions=False)
    assert "chitty guide rebase TASK-12" in help_result.output
    assert "rebase accept an optional ticket ID" in help_result.output


def test_stopped_rebase_injects_text_for_both_guides_and_backends(
    tmp_path_factory: pytest.TempPathFactory, subtests: pytest.Subtests
):
    """Work and repair guides gain the rebase text only during a stopped rebase of either kind, in
    the CLI too, so agents finish the rebase before other work.
    """
    insertion = (Path(__file__).parents[1] / "src/chitty/roles/rebase.md").read_text().rstrip()
    for backend in ("rebase-merge", "rebase-apply"):
        with subtests.test(backend=backend):
            root = repository(tmp_path_factory, backend)
            for directory in (root, root / "nested"):
                directory.mkdir(exist_ok=True)
                for role in ("work", "repair"):
                    output = guide(role, "TASK-1", directory=directory, workflow="runner")
                    assert f"Work only on Chitty ticket TASK-1.\n\n{insertion}\n\n" in output
                    expected = guide(
                        role, "TASK-1", directory=tmp_path_factory.mktemp("dir"), workflow="runner"
                    )
                    assert output.replace(insertion + "\n\n", "", 1) == expected
                    previous = Path.cwd()
                    try:
                        os.chdir(directory)
                        cli_output = (
                            CliRunner()
                            .invoke(cli, ["guide", role, "TASK-1"], catch_exceptions=False)
                            .output
                        )
                    finally:
                        os.chdir(previous)
                    assert cli_output == output
            unrelated = tmp_path_factory.mktemp("dir")
            for role in ("review", "plan", "cold-read"):
                ticket_id = "TASK-1" if role == "review" else None
                assert guide(role, ticket_id, directory=root, workflow="runner") == guide(
                    role, ticket_id, directory=unrelated, workflow="runner"
                )
            git(root, "rebase", "--abort")
            for role in ("work", "repair"):
                assert guide(role, "TASK-1", directory=root, workflow="runner") == guide(
                    role, "TASK-1", directory=unrelated, workflow="runner"
                )


def test_outside_repository_and_missing_directory(tmp_path_factory: pytest.TempPathFactory):
    """Outside a repo the work and repair guides come without rebase text, and a missing folder
    raises.
    """
    outside = tmp_path_factory.mktemp("dir")
    result = subprocess.run(
        ["git", "rev-parse", "--is-inside-work-tree"],
        cwd=outside,
        check=False,
        capture_output=True,
    )
    assert result.returncode != 0
    for role in ("work", "repair"):
        with pytest.raises(ChittyError):
            guide(role, "TASK-1", directory=outside / "missing", workflow="runner")
        assert guide(role, "TASK-1", directory=outside, workflow="runner") == guide(
            role, "TASK-1", directory=tmp_path_factory.mktemp("dir"), workflow="runner"
        )


def test_linked_worktree_detects_its_stopped_rebase(tmp_path_factory: pytest.TempPathFactory):
    """A stopped rebase in a linked worktree adds the rebase text there, since runner agents work in
    worktrees.
    """
    root = repository(tmp_path_factory, "rebase-merge")
    git(root, "rebase", "--abort")
    linked = tmp_path_factory.mktemp("dir")
    linked.rmdir()
    git(root, "worktree", "add", "--quiet", "--detach", str(linked), "main")
    git(linked, "checkout", "--quiet", "-b", "linked-topic")
    (linked / "conflict.txt").write_text("linked\n")
    git(linked, "commit", "--quiet", "-am", "linked")
    result = subprocess.run(
        ["git", "rebase", "topic"], check=False, cwd=linked, capture_output=True
    )
    assert result.returncode != 0
    insertion = (Path(__file__).parents[1] / "src/chitty/roles/rebase.md").read_text().rstrip()
    outside = tmp_path_factory.mktemp("dir")
    for role in ("work", "repair"):
        output = guide(role, "TASK-1", directory=linked, workflow="runner")
        assert f"Work only on Chitty ticket TASK-1.\n\n{insertion}\n\n" in output
        assert output.replace(insertion + "\n\n", "", 1) == guide(
            role, "TASK-1", directory=outside, workflow="runner"
        )
