"""Runner failures are recorded on their ticket branch, not on main."""

import re
import stat

from click.testing import Result

from tests.conftest import ClaimsRepo


def make_doing_branch(claims: ClaimsRepo) -> None:
    claims.run("edit", "TASK-1", "-s", "doing")
    claims.git("branch", "task-1", "main")


def set_setup_failure_on_main(claims: ClaimsRepo) -> str:
    config = claims.root / "chitty.toml"
    config.write_text(config.read_text().replace('setup = "true"', 'setup = "false"'))
    claims.git("add", "chitty.toml")
    claims.git("commit", "--quiet", "-m", "fail setup")
    return claims.git("rev-parse", "main").strip()


def test_work_setup_failure_is_only_recorded_on_branch(claims: ClaimsRepo):
    """A failed setup is recorded once on the ticket branch and leaves `main` alone, yet the ticket
    still shows as `error` so `chitty run --errors` picks it up.
    """
    make_doing_branch(claims)
    before = set_setup_failure_on_main(claims)

    claims.run("run", "--ticket", "TASK-1")

    assert claims.git("rev-parse", "main").strip() == before
    tip = assert_branch_error(claims, "setup", "setup exited with status 1")
    assert tip.count("setup exited with status 1") == 1
    assert "Error output:" not in tip
    assert_main_error_visible(claims)
    assert "status: doing" in main_ticket(claims)


def test_missing_setup_command_is_recorded_on_branch(claims: ClaimsRepo):
    """A setup command that does not exist is recorded as `setup command not found`, so the person
    sees a config typo rather than a bare exit status.
    """
    make_doing_branch(claims)
    config = claims.root / "chitty.toml"
    config.write_text(
        re.sub(
            r"^setup = .*$",
            'setup = "no-such-chitty-setup-command"',
            config.read_text(),
            flags=re.MULTILINE,
        )
    )
    claims.git("add", "chitty.toml")
    claims.git("commit", "--quiet", "-m", "configure missing setup")

    claims.run("run", "--ticket", "TASK-1")

    assert_branch_error(claims, "setup", "setup command not found: no-such-chitty-setup-command")


def fail_agent_on_branch(claims: ClaimsRepo) -> Result:
    """Run `TASK-1` with an agent that commits work, then exits 7."""
    fake = claims.root / "bin" / "fake"
    fake.write_text(
        "#!/bin/sh\necho AGENT_LINE_1\necho AGENT_LINE_2\n"
        "echo work > work.txt\ngit add work.txt\ngit commit --quiet -m work\nexit 7\n"
    )
    fake.chmod(fake.stat().st_mode | stat.S_IXUSR)
    return claims.run("run", "--ticket", "TASK-1")


def test_agent_failure_keeps_error_and_message_on_branch(claims: ClaimsRepo):
    """An agent that commits and then fails gets one error note with its output on the branch, so
    the repair agent can see what went wrong without touching `main`.
    """
    make_doing_branch(claims)
    before = claims.git("rev-parse", "main")

    result = fail_agent_on_branch(claims)

    assert claims.git("rev-parse", "main") == before
    tip = assert_branch_error(claims, "agent", "agent exited with status 7")
    for text in (
        "Runner error (agent): agent exited with status 7:",
        "AGENT_LINE_1",
        "AGENT_LINE_2",
    ):
        assert tip.count(text) == 1, text
    assert tip.index("Error output:") < tip.index("AGENT_LINE_1")
    assert_main_error_visible(claims)
    assert "status: doing" in main_ticket(claims)
    assert "doing → error" in result.stdout


def failing_fake(claims: ClaimsRepo):
    fake = claims.root / "bin" / "fake"
    fake.write_text(
        "#!/bin/sh\necho scratch > scratch.txt\necho 'Error: Model \"x\" not found'\nexit 7\n"
    )
    fake.chmod(fake.stat().st_mode | stat.S_IXUSR)


def test_agent_start_failure_on_todo_stops_and_leaves_todo(claims: ClaimsRepo):
    """An agent that fails before committing stops the run and leaves the ticket `todo`, so a broken
    agent setup (such as a bad model) does not mark tickets as errors.
    """
    before = claims.git("rev-parse", "main").strip()
    failing_fake(claims)
    result = claims.run("run", "--ticket", "TASK-1", exit_code=1)
    assert (
        "agent failed before committing anything; TASK-1 left at todo: "
        "agent exited with status 7:" in result.stderr
    )
    assert 'Error: Model "x" not found' in result.stderr
    tip = claims.git("show", "task-1:chitty/tasks/TASK-1--claim-me.md")
    assert "status: todo" in tip
    assert "Runner error" not in tip
    assert claims.git("rev-parse", "main").strip() == before
    assert claims.json("show", "TASK-1")["status"] == "todo"
    assert (claims.root / ".worktrees/task-1/scratch.txt").exists()
    assert claims.git("rev-list", "--count", "main..task-1").strip() == "3"


def test_agent_start_failure_on_doing_leaves_doing(claims: ClaimsRepo):
    """A failed agent start records the attempt but adds no error or status change."""
    make_doing_branch(claims)
    before = claims.git("rev-parse", "task-1").strip()
    failing_fake(claims)
    claims.run("run", "--ticket", "TASK-1", exit_code=1)
    assert claims.git("rev-parse", "task-1^").strip() == before
    tip = claims.git("show", "task-1:chitty/tasks/TASK-1--claim-me.md")
    assert "ran work with agent_command" in tip
    assert "status: doing" in tip
    assert "Runner error" not in tip


def test_repair_start_failure_stops_and_leaves_error(claims: ClaimsRepo):
    """A repair agent that fails before committing stops the run and leaves the ticket at `error`,
    so a broken agent cannot pile up error notes.
    """
    make_doing_branch(claims)
    fail_agent_on_branch(claims)
    failing_fake(claims)
    before = claims.git("rev-parse", "task-1").strip()
    result = claims.run("run", "--errors", exit_code=1)
    assert "agent failed before committing anything; TASK-1 left at error:" in result.stderr
    assert claims.git("rev-parse", "task-1^").strip() == before
    assert "ran work with agent_command" in claims.git(
        "show", "task-1:chitty/tasks/TASK-1--claim-me.md"
    )


def assert_branch_error(claims: ClaimsRepo, phase: str, message: str) -> str:
    """The newest commit on `task-1` is the one that records the error."""
    path = "chitty/tasks/TASK-1--claim-me.md"
    tip = claims.git("show", f"task-1:{path}")
    assert "status: error" in tip
    assert f"Runner error ({phase})" in tip
    assert message in tip
    parent = claims.git("show", f"task-1~1:{path}")
    assert "status: error" not in parent
    assert f"Runner error ({phase})" not in parent
    return tip


def main_ticket(claims: ClaimsRepo) -> str:
    return claims.git("show", "main:chitty/tasks/TASK-1--claim-me.md")


def assert_main_error_visible(claims: ClaimsRepo) -> None:
    from chitty.store import Repo, next_action

    assert claims.json("show", "TASK-1")["status"] == "error"
    assert str(next_action(Repo.open(claims.root), modes=("errors",)).id) == "TASK-1"
