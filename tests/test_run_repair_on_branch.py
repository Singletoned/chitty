import subprocess
import sys

import pytest

from chitty.store import Repo
from tests.conftest import RunnerRepo


@pytest.fixture(autouse=True)
def main_setup(runner: RunnerRepo) -> None:
    Repo.open(runner.root).refresh_setup()


def repair_ticket(runner: RunnerRepo, status="review"):
    ticket = runner.json("add", "Repair branch", "-d", "Description.", "-s", "error")["id"]
    write_repair_agent(runner, ticket, status)
    return ticket


def write_repair_agent(runner: RunnerRepo, ticket, status):
    fake = runner.bindir / "fake-agent"
    fake.write_text(
        f"#!{sys.executable}\n"
        "from pathlib import Path\n"
        "import subprocess\n"
        "Path('repair.py').write_text('fixed = True\\n')\n"
        "subprocess.run(['git', 'add', 'repair.py'], check=True)\n"
        "subprocess.run(['git', 'commit', '--quiet', '-m', 'repair', "
        f"'-m', 'Task: {ticket}'], check=True)\n"
        f"subprocess.run(['chitty', 'edit', {ticket!r}, '-s', {status!r}"
        + (" , '--note', 'Agent needs a person']" if status == "blocked" else "]")
        + ", check=True)\n"
    )
    fake.chmod(fake.stat().st_mode | __import__("stat").S_IXUSR)


def test_unbranched_error_repair_creates_branch_and_leaves_main_unchanged(
    runner: RunnerRepo,
):
    """Repairing an `error` ticket with no branch creates one and leaves `main` and the main
    checkout's branch alone.
    """
    ticket = runner.json("add", "Unbranched repair", "-d", "Description.", "-s", "error")["id"]
    write_repair_agent(runner, ticket, "review")
    before = main_head(runner)

    runner.run("run", "--errors")

    assert main_head(runner) == before
    assert runner.json("show", ticket)["status"] == "review"
    branch = ticket.lower()
    assert (
        subprocess.run(
            ["git", "branch", "--show-current"],
            cwd=runner.root,
            check=True,
            capture_output=True,
            text=True,
        ).stdout.strip()
        == "main"
    )
    assert (
        subprocess.run(
            ["git", "rev-parse", branch],
            cwd=runner.root,
            check=True,
            capture_output=True,
            text=True,
        ).returncode
        == 0
    )


def main_head(runner: RunnerRepo) -> str:
    return runner.git("rev-parse", "main")


def test_review_repair_stays_on_branch_with_attempt_event(runner: RunnerRepo):
    """A repair that moves its ticket to `review` stays on its branch with its attempt event,
    and cleanup keeps that branch.
    """
    ticket = repair_ticket(runner)
    runner.git("branch", ticket.lower())
    before = main_head(runner)
    branch_head = subprocess.run(
        ["git", "rev-parse", ticket.lower()],
        cwd=runner.root,
        check=True,
        capture_output=True,
        text=True,
    ).stdout.strip()

    result = runner.run("run", "--errors")

    assert f"kept merged branch {ticket.lower()}: {ticket} is error" in result.stderr
    assert "removed merged branch" not in result.stderr
    assert result.stdout == f"{ticket}: error → review\n", result.stderr
    assert main_head(runner) == before, result.stdout + result.stderr
    assert runner.json("show", ticket)["status"] == "review"
    commits = subprocess.run(
        ["git", "log", "--format=%s", branch_head + ".." + ticket.lower()],
        cwd=runner.root,
        check=True,
        capture_output=True,
        text=True,
    ).stdout.splitlines()
    assert commits == [
        f"chitty: edit {ticket} Repair branch",
        "repair",
        f"chitty: edit {ticket} Repair branch",
    ]


def test_blocked_repair_appends_runner_note_on_branch(runner: RunnerRepo):
    """A repair agent that blocks its ticket keeps its own note and owner, and the runner's note
    follows it on the branch.
    """
    ticket = repair_ticket(runner, "blocked")
    owner = "repair-agent"
    runner.run("edit", ticket, "--owner", owner)
    runner.git("branch", ticket.lower())
    before = main_head(runner)

    run_result = runner.run("run", "--errors")

    assert main_head(runner) == before, run_result.stdout + run_result.stderr
    result = runner.json("show", ticket)
    assert result["status"] == "blocked"
    assert result["owner"] == owner
    path = next(
        (runner.root / ".worktrees" / ticket.lower() / "chitty/tasks").glob(f"{ticket}--*.md")
    )
    text = path.read_text()
    assert "Agent needs a person" in text
    assert text.index("Agent needs a person") < text.index(
        "Repair agent determined that human action is required."
    )
