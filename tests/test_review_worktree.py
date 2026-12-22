import subprocess
import sys
from pathlib import Path
from unittest import mock

import pytest

from chitty.git import rebase_in_progress
from tests.conftest import ReviewMergeRepo
from tests.test_protected_paths import protect


def configure_check(repo: ReviewMergeRepo, body: str) -> None:
    script = repo.tmp / "manual_check.py"
    script.write_text("from pathlib import Path\nimport time\n" + body)
    config = repo.root / "chitty.toml"
    lines = config.read_text().splitlines()
    lines = [
        f'check = "{sys.executable} {script}"' if line.startswith("check = ") else line
        for line in lines
    ]
    config.write_text("\n".join(lines) + "\n")
    repo.git("add", "chitty.toml")
    repo.git("commit", "--quiet", "-m", "configure check")


def test_runs_check_for_review(review_repo: ReviewMergeRepo):
    marker = review_repo.logs / "check"
    setup = review_repo.logs / "setup"
    configure_check(
        review_repo,
        "if Path('.git').is_file():\n"
        f"    Path({str(marker)!r}).write_text(\n"
        f"        str(Path.cwd()) + ':' + Path({str(setup)!r}).read_text())\n",
    )
    review_repo.branch_for_review()
    marker.unlink(missing_ok=True)
    result = review_repo.run("worktree", "task", "1")
    assert result.stdout == f"{review_repo.worktree}\n"
    assert marker.read_text() == f"{review_repo.worktree}:merged"


@pytest.mark.parametrize("case", ["exit", "missing", "timeout", "dirty"])
def test_refuses_on_check(review_repo: ReviewMergeRepo, case: str):
    bodies = {
        "exit": "raise SystemExit(3)",
        "timeout": "time.sleep(3)",
        "dirty": "Path('stray-check.txt').write_text('dirty')",
        "missing": "pass",
    }
    # The review transition also runs the check; fail only in a linked worktree.
    configure_check(
        review_repo,
        f"if Path('.git').is_file():\n    {bodies[case]}\n"
        + ("else:\n    time.sleep(2)\n" if case == "timeout" else ""),
    )
    executable = review_repo.tmp / "bin" / "missing-chitty-test-command"
    if case == "missing":
        config = review_repo.root / "chitty.toml"
        lines = config.read_text().splitlines()
        lines = [
            'check = "missing-chitty-test-command"' if line.startswith("check = ") else line
            for line in lines
        ]
        config.write_text("\n".join(lines) + "\n")
        review_repo.git("add", "chitty.toml")
        review_repo.git("commit", "--quiet", "-m", "missing check")
        # Set review with a working executable, then remove it before preparation.
        executable.write_text("#!/bin/sh\nexit 0\n")
        executable.chmod(0o755)
    review_repo.branch_for_review()
    if case == "missing":
        executable.unlink()
    if case == "timeout":
        # Setup takes longer than the check's limit, so the limit must not apply to it.
        setup = review_repo.tmp / "setup.py"
        setup.write_text("import time\ntime.sleep(2)\n" + setup.read_text())
        from chitty.run import run_logged

        with mock.patch(
            "chitty.run.run_logged",
            side_effect=lambda phase, command, worktree, timeout: run_logged(
                phase, command, worktree, 1 if phase == "check" else timeout
            ),
        ):
            result = review_repo.run("worktree", "task", "1", exit_code=1)
    else:
        result = review_repo.run("worktree", "task", "1", exit_code=1)
    assert result.stdout == ""
    assert "cannot prepare TASK-1 for review" in result.stderr
    assert str(review_repo.worktree) in result.stderr
    assert {
        "exit": "status 3",
        "missing": "not found",
        "timeout": "timed out",
        "dirty": "stray-check.txt",
    }[case] in result.stderr
    assert review_repo.ticket().frontmatter.status == "review"


def test_interrupted_check(review_repo: ReviewMergeRepo):
    review_repo.branch_for_review()
    from chitty.run import run_logged

    def interrupted(phase, *args):
        if phase == "check":
            raise KeyboardInterrupt
        return run_logged(phase, *args)

    with mock.patch("chitty.run.run_logged", side_effect=interrupted):
        result = review_repo.run("worktree", "task", "1", exit_code=130)
    assert "interrupted during check" in result.stderr


@pytest.mark.parametrize("case", ["review", "todo"])
def test_no_check(review_repo: ReviewMergeRepo, case: str):
    if case == "review":
        config = review_repo.root / "chitty.toml"
        config.write_text(
            "\n".join(
                line for line in config.read_text().splitlines() if not line.startswith("check = ")
            )
            + "\n"
        )
        review_repo.git("add", "chitty.toml")
        review_repo.git("commit", "--quiet", "-m", "remove check")
        review_repo.branch_for_review()
    else:
        configure_check(review_repo, "raise SystemExit(3)\n")
    result = review_repo.run("worktree", "task", "1")
    assert result.stdout == f"{review_repo.worktree}\n"


def test_prepares_review(review_repo: ReviewMergeRepo):
    review_repo.branch_for_review()
    review_repo.move_main()
    result = review_repo.run("worktree", "task", "1")
    assert result.stdout == f"{review_repo.worktree}\n"
    review_repo.git("merge-base", "--is-ancestor", "main", "HEAD", cwd=review_repo.worktree)
    head = review_repo.git("rev-parse", "HEAD", cwd=review_repo.worktree)
    assert (review_repo.logs / "setup").read_text() == "merged"
    result = review_repo.run("worktree", "task", "1")
    assert result.stdout == f"{review_repo.worktree}\n"
    assert review_repo.git("rev-parse", "HEAD", cwd=review_repo.worktree) == head


@pytest.mark.parametrize("case", ["untracked", "conflict", "config", "agents", "protected"])
def test_refuses_review(review_repo: ReviewMergeRepo, case: str):
    if case == "protected":
        protect(review_repo, "shared.txt")
    review_repo.branch_for_review(shared="branch\n" if case == "conflict" else None)
    if case == "conflict":
        review_repo.move_main(shared="main\n")
    if case in ("config", "agents", "protected"):
        review_repo.git("switch", "--quiet", "task-1")
        path = {"config": "chitty.toml", "agents": "AGENTS.md", "protected": "shared.txt"}[case]
        target = review_repo.root / path
        text = target.read_text()
        if case == "agents":
            text = text.replace("<!-- chitty:end -->", "changed\n<!-- chitty:end -->")
        else:
            text += "\n# changed\n"
        target.write_text(text)
        review_repo.git("add", path)
        review_repo.git("commit", "--quiet", "-m", "change file")
        review_repo.git("switch", "--quiet", "main")
    review_repo.git("worktree", "add", "--quiet", str(review_repo.worktree), "task-1")
    if case == "untracked":
        (review_repo.worktree / "stray.txt").write_text("untracked")
    before = review_repo.git("rev-parse", "task-1")
    result = review_repo.run("worktree", "task", "1", exit_code=1)
    path = {
        "untracked": "stray.txt",
        "conflict": "shared.txt",
        "config": "chitty.toml",
        "agents": "AGENTS.md",
        "protected": "shared.txt",
    }[case]
    assert result.stdout == ""
    assert "cannot prepare TASK-1 for review" in result.stderr
    assert path in result.stderr
    assert str(review_repo.worktree) in result.stderr
    assert not (review_repo.logs / "setup").exists()
    assert review_repo.ticket().frontmatter.status == "review"
    assert not rebase_in_progress(review_repo.worktree)
    if case in ("untracked", "conflict"):
        assert review_repo.git("rev-parse", "task-1") == before


def test_interrupted_rebase(review_repo: ReviewMergeRepo):
    review_repo.branch_for_review(shared="branch\n")
    review_repo.move_main(shared="main\n")

    def interrupted(root: Path, onto: str) -> list[str]:
        subprocess.run(["git", "rebase", onto], cwd=root, capture_output=True, check=False)
        raise KeyboardInterrupt

    with mock.patch("chitty.git.rebase_onto", side_effect=interrupted):
        result = review_repo.run("worktree", "task", "1", exit_code=130)
    assert "interrupted during rebase" in result.stderr
    assert not rebase_in_progress(review_repo.worktree)
