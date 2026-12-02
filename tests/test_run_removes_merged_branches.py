import shutil
import subprocess

from chitty import locks
from chitty.model import STATUSES
from tests.conftest import LandingRepo


def run_cleanup(landing: LandingRepo):
    return landing.run("run", "--errors", exit_code=3)


def exists(landing: LandingRepo, branch):
    return bool(landing.git("branch", "--list", branch).strip())


def test_removes_done_and_unknown_branches(landing: LandingRepo):
    landing.git("worktree", "remove", str(landing.worktree))
    landing.git("branch", "-D", landing.branch)
    second = landing.json("add", "Done too", "-d", "Description.")["id"]
    for ticket in (landing.ticket, second):
        task = next((landing.root / "chitty/tasks").glob(f"{ticket}--*.md"))
        task.write_text(task.read_text().replace("status: todo", "status: done"))
        landing.git("add", str(task))
    landing.git("commit", "--quiet", "-m", "finish tickets")
    landing.git("branch", second.lower())
    landing.git("branch", "task-999")
    landing.git("commit", "--allow-empty", "--quiet", "-m", "advance main")
    landing.branch = landing.ticket.lower()
    landing.worktree = landing.root / ".worktrees" / landing.branch
    landing.git("branch", landing.branch)
    landing.git("worktree", "add", "--quiet", str(landing.worktree), landing.branch)
    result = run_cleanup(landing)
    for branch in (landing.branch, second.lower(), "task-999"):
        assert not exists(landing, branch)
        assert f"removed merged branch {branch}" in result.stderr
    assert not landing.worktree.exists()


def test_removes_merged_old_prefix_branch(landing: LandingRepo):
    landing.git("worktree", "remove", str(landing.worktree))
    landing.git("branch", "-D", landing.branch)
    task = next((landing.root / "chitty/tasks").glob("TASK-1--*.md"))
    task.write_text(task.read_text().replace("status: todo", "status: done"))
    config = landing.root / "chitty.toml"
    config.write_text(
        config.read_text().replace('prefix = "TASK"', 'prefix = "TK"\nold_prefixes = ["TASK"]')
    )
    landing.git("add", str(task), "chitty.toml")
    landing.git("commit", "--quiet", "-m", "finish and change prefix")
    landing.git("branch", "task-1")
    result = run_cleanup(landing)
    assert not exists(landing, "task-1")
    assert "removed merged branch task-1" in result.stderr


def test_removes_archived_tickets_in_non_done_statuses(landing: LandingRepo):
    branches = []
    for status in STATUSES:
        if status == "done":
            continue
        initial_status = "todo" if status == "dropped" else status
        ticket = landing.json(
            "add", f"Archived {status}", "-d", "Description.", "-s", initial_status
        )["id"]
        landing.run("archive", ticket)
        if status == "dropped":
            path = next((landing.root / "chitty/tasks/archive").glob(f"{ticket}--*.md"))
            path.write_text(path.read_text().replace("status: todo\n", "status: dropped\n"))
            landing.git("add", str(path))
            landing.git("commit", "--quiet", "-m", "simulate previously archived dropped ticket")
        branch = ticket.lower()
        landing.git("branch", branch)
        branches.append(branch)
    result = run_cleanup(landing)
    for branch in branches:
        assert not exists(landing, branch)
        assert f"removed merged branch {branch}" in result.stderr


def test_keeps_non_done_statuses(landing: LandingRepo):
    tickets = {}
    for status in ("todo", "doing", "review", "error", "blocked"):
        ticket = landing.json("add", f"Ticket {status}", "-d", "Description.", "-s", status)["id"]
        tickets[ticket] = status
        landing.git("branch", ticket.lower())
    result = landing.run("run", "--mode", "review", "--owner", "nobody", exit_code=3)
    for ticket, status in tickets.items():
        assert exists(landing, ticket.lower())
        assert f"kept merged branch {ticket.lower()}: {ticket} is {status}" in result.stderr


def test_keeps_locked_branch(landing: LandingRepo):
    landing.git("branch", "task-999")
    with locks.run_lock(landing.root, "TASK-999", actor="test", mode="work"):
        result = run_cleanup(landing)
    assert exists(landing, "task-999")
    assert "kept merged branch task-999: run lock is held" in result.stderr


def test_keeps_archived_ticket_with_untracked_worktree(landing: LandingRepo):
    ticket = landing.json("add", "Archived planning", "-d", "Description.", "-s", "planning")["id"]
    landing.run("archive", ticket)
    branch = ticket.lower()
    landing.git("branch", branch)
    worktree = landing.root / ".worktrees" / branch
    landing.git("worktree", "add", "--quiet", str(worktree), branch)
    (worktree / "untracked.txt").write_text("untracked")
    result = run_cleanup(landing)
    assert exists(landing, branch)
    assert f"kept merged branch {branch}: worktree has uncommitted changes" in result.stderr


def test_keeps_untracked_worktree(landing: LandingRepo):
    landing.git("branch", "task-999")
    worktree = landing.root / ".worktrees/task-999"
    landing.git("worktree", "add", "--quiet", str(worktree), "task-999")
    (worktree / "x.txt").write_text("untracked")
    result = run_cleanup(landing)
    assert exists(landing, "task-999")
    assert "kept merged branch task-999:" in result.stderr


def test_prunes_deleted_worktree(landing: LandingRepo):
    shutil.rmtree(landing.worktree)
    run_cleanup(landing)
    assert exists(landing, landing.branch)


def test_keeps_invalid_ticket_branch(landing: LandingRepo):
    landing.git("branch", "task-feature-extra")
    result = run_cleanup(landing)
    assert exists(landing, "task-feature-extra")
    assert "removed merged branch task-feature-extra" not in result.stderr


def test_keeps_ahead_non_ticket_and_remote(landing: LandingRepo):
    landing.git("branch", "feature")
    landing.git("update-ref", "refs/remotes/origin/task-999", "main")
    (landing.worktree / "ahead").write_text("ahead")
    landing.git("add", "ahead", cwd=landing.worktree)
    landing.git("commit", "--quiet", "-m", "ahead", cwd=landing.worktree)
    run_cleanup(landing)
    assert exists(landing, landing.branch)
    assert exists(landing, "feature")
    assert landing.git("show-ref", "--verify", "refs/remotes/origin/task-999")


def conflict(landing: LandingRepo, command):
    (landing.root / "a.txt").write_text("base\n")
    landing.git("add", "a.txt")
    landing.git("commit", "--quiet", "-m", "base file")
    landing.git("merge", "--quiet", "main", cwd=landing.worktree)
    (landing.worktree / "a.txt").write_text("branch\n")
    landing.git("add", "a.txt", cwd=landing.worktree)
    landing.git("commit", "--quiet", "-m", "branch change", cwd=landing.worktree)
    (landing.root / "a.txt").write_text("main\n")
    landing.git("add", "a.txt")
    landing.git("commit", "--quiet", "-m", "main change")
    result = subprocess.run(
        ["git", command, "main"], cwd=landing.worktree, capture_output=True, check=False
    )
    assert result.returncode != 0
    run_cleanup(landing)
    assert exists(landing, landing.branch)


def test_rebase_in_progress(landing: LandingRepo):
    conflict(landing, "rebase")


def test_merge_in_progress(landing: LandingRepo):
    conflict(landing, "merge")
