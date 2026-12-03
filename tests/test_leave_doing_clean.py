import os

from chitty.model import STATUSES
from chitty.store import Edit, Repo
from tests.conftest import DoingRepo


def test_refuses_dirty_transition(doing: DoingRepo):
    """Moving a `doing` ticket to a status like `todo` from a dirty worktree is refused
    and names the files, so a worker cannot walk away from uncommitted work.
    """
    for status in STATUSES:
        if status in ("doing", "review", "blocked", "done"):
            continue
        doing.make_worktree()
        doing.dirty()
        head = doing.git("rev-parse", "HEAD", cwd=doing.worktree)
        result = doing.run("edit", "TASK-1", "-s", status, "--note", "reason", exit_code=1)
        assert "`left.py`" in result.output
        assert "uncommitted changes" in result.output
        assert doing.git("rev-parse", "HEAD", cwd=doing.worktree) == head
        shown = doing.run("show", "TASK-1").output
        assert "status: doing" in shown, status
        assert "reason" not in shown
        os.chdir(doing.root)
        doing.git("worktree", "remove", "--force", str(doing.worktree))
        doing.git("branch", "-D", "task-1")


def test_blocks_when_dirty_preserving_unrelated_changes(doing: DoingRepo):
    """`blocked` is allowed from a dirty worktree and commits only the ticket, so a
    stuck worker can report the obstacle without its other changes being swept in.
    """
    doing.make_worktree()
    doing.dirty()
    config = doing.worktree / "chitty.toml"
    config.write_text(config.read_text() + "\n# external change\n")
    (doing.worktree / "staged.txt").write_text("staged change\n")
    doing.git("add", "staged.txt", cwd=doing.worktree)
    doing.run("edit", "TASK-1", "-s", "blocked", "--note", "External obstacle")
    shown = doing.run("show", "TASK-1").output
    assert "status: blocked" in shown
    assert "External obstacle" in shown
    committed = doing.git("show", "--name-only", "--format=", "HEAD", cwd=doing.worktree)
    assert committed.splitlines() == ["chitty/tasks/TASK-1--one.md"]
    status = doing.git("status", "--short", "--branch", cwd=doing.worktree).splitlines()
    assert set(status[1:]) == {" M chitty.toml", "A  staged.txt", "?? left.py"}


def test_clean_transition(doing: DoingRepo):
    """A clean worktree may move a `doing` ticket back to `todo`."""
    doing.make_worktree()
    doing.run("edit", "TASK-1", "-s", "todo")
    assert "status: todo" in doing.run("show", "TASK-1").output


def test_note_only_when_dirty(doing: DoingRepo):
    """Adding a note without a status change works in a dirty worktree."""
    doing.make_worktree()
    doing.dirty()
    doing.run("edit", "TASK-1", "--note", "reason")
    assert "reason" in doing.run("show", "TASK-1").output


def test_transition_from_todo_when_dirty(doing: DoingRepo):
    """The dirty-worktree rule applies only when leaving `doing`."""
    doing.make_worktree()
    doing.run("edit", "TASK-1", "-s", "todo")
    doing.dirty()
    doing.run("edit", "TASK-1", "-s", "planning")
    assert "status: planning" in doing.run("show", "TASK-1").output


def test_main_checkout_when_dirty(doing: DoingRepo):
    """A dirty main checkout does not block status changes, since the rule guards
    ticket worktrees only.
    """
    (doing.root / "scratch.txt").write_text("scratch\n")
    doing.run("edit", "TASK-1", "-s", "to-plan", "--note", "reason")
    assert "status: to-plan" in doing.run("show", "TASK-1").output


def test_runner_edit_when_dirty(doing: DoingRepo):
    """The runner may set `error` on a dirty worktree, so a failed run is always
    recorded.
    """
    doing.make_worktree()
    doing.dirty()
    repo = Repo.open(doing.worktree)
    repo.edit(
        repo.resolve("TASK-1"),
        Edit(status="error", note="runner", skip_verdicts=True, skip_current_version=True),
    )
    assert "status: error" in doing.run("show", "TASK-1").output
