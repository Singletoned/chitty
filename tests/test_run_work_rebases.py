import subprocess
import sys
from importlib.resources import files
from unittest import mock

import pytest

import chitty
from chitty.model import ChittyError
from tests.conftest import ReviewMergeRepo


@pytest.fixture
def work_rebases_setup(review_repo: ReviewMergeRepo):
    (review_repo.tmp / "setup.py").write_text(
        "import subprocess, sys\n"
        "from pathlib import Path\n"
        "Path(sys.argv[1]).write_text(\n"
        "    subprocess.check_output(['git', 'log', '--format=%s'], text=True))\n"
    )


def prepare_branch(review_repo: ReviewMergeRepo, status):
    review_repo.git("switch", "--quiet", "-c", "task-1")
    if status in ("doing", "error"):
        review_repo.run("edit", "1", "-s", status)
    review_repo.git("switch", "--quiet", "main")
    review_repo.move_main()


@pytest.mark.usefixtures("work_rebases_setup")
def test_doing_rebases_before_setup(review_repo: ReviewMergeRepo):
    """A `doing` branch is rebased onto `main` before setup, so setup and the agent see current
    `main`.
    """
    prepare_branch(review_repo, "doing")
    review_repo.run("run", "--mode", "work")
    assert "main moved" in (review_repo.logs / "setup").read_text()
    subprocess.run(
        ["git", "merge-base", "--is-ancestor", "main", "task-1"],
        cwd=review_repo.root,
        check=True,
    )


@pytest.mark.usefixtures("work_rebases_setup")
def test_rebase_failure_is_recorded(review_repo: ReviewMergeRepo):
    """A failed rebase is recorded as an error on the branch without starting the agent, and
    untracked files survive.
    """
    prepare_branch(review_repo, "doing")
    review_repo.git("worktree", "add", ".worktrees/task-1", "task-1")
    untracked = review_repo.root / ".worktrees/task-1/u.txt"
    untracked.write_text("saved contents\n")
    with mock.patch("chitty.run.git.rebase_onto", side_effect=ChittyError("boom")):
        review_repo.run("run", "--mode", "work")
    ticket_path = review_repo.git("ls-tree", "-r", "--name-only", "task-1", "chitty/tasks").strip()
    ticket = review_repo.git("show", f"task-1:{ticket_path}")
    assert "status: error" in ticket
    assert "Runner error (rebase)" in ticket
    assert "boom" in ticket
    assert not (review_repo.logs / "agent").exists()
    assert untracked.read_text() == "saved contents\n"
    result = subprocess.run(
        ["git", "show-ref", "--verify", "--quiet", "refs/chitty/stash/TASK-1"],
        cwd=review_repo.root,
        check=False,
    )
    assert result.returncode == 1


@pytest.mark.usefixtures("work_rebases_setup")
def test_todo_rebases_before_setup(review_repo: ReviewMergeRepo):
    """A `todo` ticket's branch is rebased before setup and the claim is committed on it."""
    prepare_branch(review_repo, "todo")
    review_repo.run("run", "--mode", "work")
    assert "main moved" in (review_repo.logs / "setup").read_text()
    log = subprocess.check_output(
        ["git", "log", "-p", "task-1", "--", "chitty/tasks"], cwd=review_repo.root, text=True
    )
    assert "+status: doing" in log


@pytest.mark.usefixtures("work_rebases_setup")
def test_error_rebases_before_setup(review_repo: ReviewMergeRepo):
    """An `error` ticket's branch is rebased before setup, so repair starts from current `main`."""
    prepare_branch(review_repo, "error")
    review_repo.run("run", "--errors")
    assert "main moved" in (review_repo.logs / "setup").read_text()
    assert (review_repo.logs / "agent").exists()


@pytest.fixture
def saved_work_setup(review_repo: ReviewMergeRepo):
    (review_repo.tmp / "setup.py").write_text(
        "import subprocess, sys\n"
        "from pathlib import Path\n"
        "Path(sys.argv[1]).write_text(\n"
        "    subprocess.check_output(['git', 'status', '--porcelain'], text=True))\n"
    )


def run_with_saved_work(review_repo: ReviewMergeRepo, filename):
    review_repo.git("switch", "--quiet", "-c", "task-1")
    review_repo.run("edit", "1", "-s", "doing")
    review_repo.git("switch", "--quiet", "main")
    review_repo.move_main(shared="main\n")
    review_repo.git("worktree", "add", ".worktrees/task-1", "task-1")
    (review_repo.worktree / filename).write_text("uncommitted\n")
    review_repo.run("run", "--mode", "work")
    ticket_path = review_repo.git("ls-tree", "-r", "--name-only", "task-1", "chitty/tasks").strip()
    ticket = review_repo.git("show", f"task-1:{ticket_path}")
    ref = subprocess.run(
        ["git", "rev-parse", "--verify", "--quiet", "refs/chitty/stash/TASK-1"],
        cwd=review_repo.worktree,
        capture_output=True,
        check=False,
    )
    return ticket, ref.returncode


@pytest.mark.usefixtures("saved_work_setup")
def test_unrestorable_work_is_noted(review_repo: ReviewMergeRepo):
    """Uncommitted work that does not reapply after the rebase is kept in `refs/chitty/stash/<ID>`
    and noted on the ticket, so it is never lost.
    """
    ticket, ref_status = run_with_saved_work(review_repo, "shared.txt")
    assert (
        "Uncommitted changes from before the rebase did not apply cleanly; "
        "they are in refs/chitty/stash/TASK-1." in ticket
    )
    assert ref_status == 0
    assert (review_repo.logs / "setup").read_text() == ""
    assert (review_repo.logs / "agent").exists()


@pytest.mark.usefixtures("saved_work_setup")
def test_restorable_work_is_not_noted(review_repo: ReviewMergeRepo):
    """Uncommitted work that reapplies cleanly leaves no stash ref or note."""
    ticket, ref_status = run_with_saved_work(review_repo, "other.txt")
    assert "Uncommitted changes from before the rebase" not in ticket
    assert ref_status != 0


@pytest.fixture
def conflict_agent_setup(review_repo: ReviewMergeRepo):
    agent = review_repo.tmp / "bin" / "fake-prompt"
    agent.write_text(
        f"#!{sys.executable}\n"
        "import subprocess, sys\n"
        "from pathlib import Path\n"
        f"with Path({str(review_repo.logs / 'prompt')!r}).open('a') as log:\n"
        "    state = subprocess.run(['git', 'rev-parse', '-q', '--verify', "
        "'REBASE_HEAD'], stdout=subprocess.DEVNULL).returncode\n"
        "    log.write(str(state) + '\\n' + sys.argv[-1] + '\\n')\n"
    )
    agent.chmod(0o755)
    config = review_repo.root / "chitty.toml"
    text = config.read_text()
    import re

    text = re.sub(r'agent_command = ".*"', 'agent_command = "fake-prompt {prompt}"', text)
    config.write_text(text)
    review_repo.git("add", "chitty.toml")
    review_repo.git("commit", "--quiet", "-m", "prompt agent")


def conflict(review_repo: ReviewMergeRepo, status, dirty=False):
    review_repo.git("switch", "--quiet", "-c", "task-1")
    review_repo.run("edit", "1", "-s", status)
    (review_repo.root / "shared.txt").write_text("branch\n")
    review_repo.git("add", "shared.txt")
    review_repo.git("commit", "--quiet", "-m", "branch change")
    review_repo.git("switch", "--quiet", "main")
    review_repo.move_main(shared="main\n")
    if dirty:
        review_repo.git("worktree", "add", ".worktrees/task-1", "task-1")
        (review_repo.worktree / "uncommitted.txt").write_text("dirty\n")
    return review_repo.run(
        "run",
        "--errors" if status == "error" else "--mode",
        *([] if status == "error" else ["work"]),
        exit_code=0 if status == "error" else 1,
    )


def assert_stopped(review_repo: ReviewMergeRepo, role="work"):
    prompt = (review_repo.logs / "prompt").read_text()
    rebase = files("chitty").joinpath("roles/rebase.md").read_text().rstrip()
    assert prompt.startswith(
        f"0\nchitty-session: role={role} ticket=TASK-1 project=repo "
        f"version={chitty.__version__}\n\n" + "Work only on Chitty ticket TASK-1.\n\n" + rebase
    )
    assert not (review_repo.logs / "setup").exists()


@pytest.mark.usefixtures("conflict_agent_setup")
def test_conflict_doing_starts_agent_with_rebase(review_repo: ReviewMergeRepo):
    """A rebase conflict on a `doing` branch starts the agent mid-rebase with the rebase guide,
    before setup.
    """
    conflict(review_repo, "doing")
    assert_stopped(review_repo)


def ticket_conflict(review_repo: ReviewMergeRepo, status):
    review_repo.git("switch", "--quiet", "-c", "task-1")
    if status == "doing":
        review_repo.run("edit", "1", "-s", "doing")
    path = next((review_repo.root / "chitty/tasks").glob("TASK-1--*.md"))
    path.write_text(path.read_text().replace("Description.", "Branch description."))
    review_repo.git("add", str(path))
    review_repo.git("commit", "--quiet", "-m", "branch ticket")
    review_repo.git("switch", "--quiet", "main")
    path.write_text(path.read_text().replace("Description.", "Main description."))
    review_repo.git("add", str(path))
    review_repo.git("commit", "--quiet", "-m", "main ticket")
    result = review_repo.run("run", "--mode", "work", exit_code=1)
    assert (review_repo.logs / "prompt").exists(), result.output
    prompt = (review_repo.logs / "prompt").read_text()
    assert prompt.startswith(
        f"0\nchitty-session: role=work ticket=TASK-1 project=repo version={chitty.__version__}\n\n"
        "Work only on Chitty ticket TASK-1.\n\n## Chitty work"
    )
    assert (review_repo.logs / "setup").exists()
    ticket = review_repo.git("show", f"task-1:{path.relative_to(review_repo.root)}")
    assert "Branch description." in ticket
    assert "Main description." not in ticket
    assert "Runner error (rebase)" not in ticket


@pytest.mark.usefixtures("conflict_agent_setup")
@pytest.mark.parametrize("status", ["doing", "todo"])
def test_ticket_conflict_starts_work_agent(review_repo: ReviewMergeRepo, status: str):
    """A conflict in the ticket file is resolved before the work agent starts."""
    ticket_conflict(review_repo, status)


@pytest.mark.usefixtures("conflict_agent_setup")
def test_conflict_error_starts_agent_with_rebase(review_repo: ReviewMergeRepo):
    """A rebase conflict on an `error` branch goes to the rebase agent too."""
    result = conflict(review_repo, "error")
    assert result.stdout == "TASK-1: error → blocked\n"
    assert_stopped(review_repo, "repair")


@pytest.mark.usefixtures("conflict_agent_setup")
def test_dirty_conflict_aborts_rebase(review_repo: ReviewMergeRepo):
    """A conflict in a worktree with uncommitted files aborts the rebase and carries on, so the
    agent never starts mid-rebase over unsaved work.
    """
    conflict(review_repo, "doing", dirty=True)
    assert (review_repo.logs / "prompt").read_text().startswith("1\n")
    assert (review_repo.logs / "setup").exists()
