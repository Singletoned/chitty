import shlex
import sys
from pathlib import Path
from unittest.mock import patch

import pytest

from chitty.errors import ChittyError
from chitty.git import DirtyWorkingTree
from chitty.run import _land
from chitty.store import NextAction
from tests.conftest import LandingRepo


def run_script(landing: LandingRepo, mode: str) -> Path:
    count = landing.tmp / "runs"
    script = landing.tmp / "check.py"
    script.write_text(
        "import pathlib, subprocess, sys\n"
        "main, count, mode = (pathlib.Path(sys.argv[1]), "
        "pathlib.Path(sys.argv[2]), sys.argv[3])\n"
        "runs = count.read_text().splitlines() if count.exists() else []\n"
        "if len(runs) >= 10: sys.exit(2)\n"
        "number = len(runs) + 1\n"
        "with count.open('a') as output: output.write(str(number) + '\\n')\n"
        "if mode == 'once' and number > 1: sys.exit(0)\n"
        "if mode in ('ticket', 'mixed') and number == 1:\n"
        "    task = next((main / 'chitty/tasks').glob('TASK-1--*.md'))\n"
        "    moved = main / 'chitty/tasks/TASK-9--moved.md'\n"
        "    moved.write_text(task.read_text())\n"
        "    paths = [moved.relative_to(main)]\n"
        "    if mode == 'mixed':\n"
        "        check = main / 'check-1.txt'\n"
        "        check.write_text('main\\n')\n"
        "        paths.append(check.relative_to(main))\n"
        "    subprocess.run(['git', '-C', str(main), 'add', *map(str, paths)], check=True)\n"
        "    subprocess.run(['git', '-C', str(main), 'commit', '--quiet',\n"
        "                    '-m', 'check move'], check=True)\n"
        "    (count.parent / 'check-commit').write_text(\n"
        "        subprocess.check_output(['git', '-C', str(main), 'rev-parse',\n"
        "                                 'HEAD'], text=True))\n"
        "if mode == 'untracked' and number == 1:\n"
        "    (main / 'added.txt').write_text('main\\n')\n"
        "elif mode == 'always' or (mode in ('once', 'conflict') and number == 1):\n"
        "    if mode == 'conflict':\n"
        "        task = next((main / 'chitty/tasks').glob('TASK-1--*.md'))\n"
        "        task.write_text(task.read_text().replace(\n"
        "            'status: todo', 'status: planning'))\n"
        "        path = task.relative_to(main)\n"
        "    else:\n"
        "        path = pathlib.Path('check-' + str(number) + '.txt')\n"
        "        (main / path).write_text('main\\n')\n"
        "    subprocess.run(['git', '-C', str(main), 'add', str(path)], check=True)\n"
        "    subprocess.run(['git', '-C', str(main), 'commit', '--quiet',\n"
        "                    '-m', 'check move'], check=True)\n"
        "    (count.parent / 'check-commit').write_text(\n"
        "        subprocess.check_output(['git', '-C', str(main), 'rev-parse',\n"
        "                                 'HEAD'], text=True))\n"
    )
    return count


def land_with_script(landing: LandingRepo, mode: str) -> Path:
    count = run_script(landing, mode)
    command = shlex.join(
        [sys.executable, str(landing.tmp / "check.py"), str(landing.root), str(count), mode]
    )
    action = NextAction("review", landing.main_repo.resolve(landing.ticket))
    _land(landing.main_repo, landing.worktree, action, "true", command)
    return count


def commits_on_branch(landing: LandingRepo) -> set[str]:
    return set(landing.git("rev-list", f"main..{landing.branch}").splitlines())


def test_ticket_only_move_lands_without_a_second_check(landing: LandingRepo):
    """If main gains only ticket-file commits during the check, landing goes ahead
    without re-running it, since ticket edits cannot break the code.
    """
    landing.finish_ticket()
    branch_subjects = landing.git("log", "--format=%s", f"main..{landing.branch}").splitlines()
    count = land_with_script(landing, "ticket")
    landed = set(landing.git("rev-list", "main").splitlines())
    assert len(count.read_text().splitlines()) == 1
    assert (landing.tmp / "check-commit").read_text().strip() in landed
    assert "chitty/tasks/TASK-9--moved.md" in landing.git("ls-tree", "-r", "--name-only", "main")
    landed_subjects = landing.git("log", "--format=%s", "main").splitlines()
    assert set(branch_subjects) <= set(landed_subjects)
    assert not landing.worktree.exists()
    assert landing.git("branch", "--list", landing.branch) == ""


def test_mixed_move_reruns_the_check(landing: LandingRepo):
    """If main gains code during the check, landing re-runs the check on the new base."""
    landing.finish_ticket()
    count = land_with_script(landing, "mixed")
    assert len(count.read_text().splitlines()) == 2
    assert not landing.worktree.exists()


def test_retries_when_main_moves_once(landing: LandingRepo):
    """If main moves during the check, landing rebases and retries, keeping main's
    new commit and the branch's work.
    """
    landing.finish_ticket()
    branch_subjects = landing.git("log", "--format=%s", f"main..{landing.branch}").splitlines()
    count = land_with_script(landing, "once")
    landed_subjects = landing.git("log", "--format=%s", "main").splitlines()
    landed = set(landing.git("rev-list", "main").splitlines())
    assert set(branch_subjects) <= set(landed_subjects)
    check_commit = (landing.tmp / "check-commit").read_text().strip()
    assert check_commit in landed
    assert len(count.read_text().splitlines()) == 2
    assert not landing.worktree.exists()
    assert landing.git("branch", "--list", landing.branch) == ""


def test_stops_after_three_main_moves(landing: LandingRepo):
    """Landing gives up after main moves during three checks, leaving the branch and
    worktree for a later try, so a busy main cannot loop it forever.
    """
    landing.finish_ticket()
    branch_commits = commits_on_branch(landing)
    start = landing.git("rev-parse", "main").strip()
    count = run_script(landing, "always")
    command = shlex.join(
        [sys.executable, str(landing.tmp / "check.py"), str(landing.root), str(count), "always"]
    )
    action = NextAction("review", landing.main_repo.resolve(landing.ticket))
    with pytest.raises(ChittyError, match="main moved during each of the 3 landing attempts"):
        _land(landing.main_repo, landing.worktree, action, "true", command)
    moved = set(landing.git("rev-list", f"{start}..main").splitlines())
    assert len(count.read_text().splitlines()) == 3
    assert len(moved) == 3
    assert not moved & branch_commits
    assert landing.worktree.exists()
    assert landing.branch in landing.git("branch", "--list", landing.branch)


def test_quick_path_stops_after_ten_ticket_moves(landing: LandingRepo):
    """The ticket-only quick path gives up after ten tries, so constant ticket edits
    on main cannot loop landing forever.
    """
    landing.finish_ticket()
    count = landing.tmp / "runs"
    command = shlex.join(
        [
            sys.executable,
            "-c",
            "import pathlib,sys; pathlib.Path(sys.argv[1]).open('a').write('run\\n')",
            str(count),
        ]
    )
    real_fast_forward = __import__("chitty.run", fromlist=["git"]).git.fast_forward
    calls = 0

    def moving_fast_forward(root, branch):
        nonlocal calls
        calls += 1
        if calls > 20:
            raise AssertionError("fast-forward called more than 20 times")
        task = next((landing.root / "chitty/tasks").glob("TASK-1--*.md"))
        moved = landing.root / f"chitty/tasks/TASK-{20 + calls}--moved.md"
        moved.write_text(task.read_text())
        landing.git("add", str(moved))
        landing.git("commit", "--quiet", "-m", "ticket move")
        return real_fast_forward(root, branch)

    with (
        patch("chitty.run.git.fast_forward", side_effect=moving_fast_forward),
        pytest.raises(ChittyError, match="main moved during each of the 10 quick landing attempts"),
    ):
        action = NextAction("review", landing.main_repo.resolve(landing.ticket))
        _land(landing.main_repo, landing.worktree, action, "true", command)
    assert calls == 11
    assert len(count.read_text().splitlines()) == 1
    assert landing.worktree.exists()
    assert landing.branch in landing.git("branch", "--list", landing.branch)


def test_conflict_on_retry_stops_before_second_check(landing: LandingRepo):
    """A conflict when rebasing onto a moved main stops the landing before another
    check, leaving main without the branch's commits.
    """
    landing.finish_ticket()
    branch_commits = commits_on_branch(landing)
    count = run_script(landing, "conflict")
    command = shlex.join(
        [sys.executable, str(landing.tmp / "check.py"), str(landing.root), str(count), "conflict"]
    )
    action = NextAction("review", landing.main_repo.resolve(landing.ticket))
    with pytest.raises(ChittyError, match="conflicts in"):
        _land(landing.main_repo, landing.worktree, action, "true", command)
    assert len(count.read_text().splitlines()) == 1
    assert not branch_commits & set(landing.git("rev-list", "main").splitlines())
    assert landing.worktree.exists()


def test_fast_forward_failure_without_main_move_is_not_retried(landing: LandingRepo):
    """A fast-forward that fails for a reason other than main moving is reported, not
    retried, and leaves main and the worktree as they were.
    """
    landing.finish_ticket()
    (landing.worktree / "added.txt").write_text("branch\n")
    landing.git("add", "added.txt", cwd=landing.worktree)
    landing.git("commit", "--quiet", "-m", "branch added file", cwd=landing.worktree)
    main_head = landing.git("rev-parse", "main").strip()
    worktree_head = landing.git("rev-parse", landing.branch, cwd=landing.worktree).strip()
    worktree_status = landing.git(
        "status", "--porcelain", "--untracked-files=all", cwd=landing.worktree
    )
    count = run_script(landing, "untracked")
    command = shlex.join(
        [sys.executable, str(landing.tmp / "check.py"), str(landing.root), str(count), "untracked"]
    )
    action = NextAction("review", landing.main_repo.resolve(landing.ticket))
    with pytest.raises(DirtyWorkingTree) as raised:
        _land(landing.main_repo, landing.worktree, action, "true", command)
    assert "main moved" not in str(raised.value)
    assert len(count.read_text().splitlines()) == 1
    assert landing.git("rev-parse", "main").strip() == main_head
    assert landing.git(
        "rev-parse", f"{landing.branch}^{{tree}}", cwd=landing.worktree
    ) == landing.git("rev-parse", f"{worktree_head}^{{tree}}", cwd=landing.worktree)
    assert (
        landing.git("status", "--porcelain", "--untracked-files=all", cwd=landing.worktree)
        == worktree_status
    )
    assert landing.worktree.exists()
