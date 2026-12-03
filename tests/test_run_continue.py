import stat
import subprocess
import sys

import pytest

from tests.conftest import RunnerRepo

# Acceptance criterion 1: the first session leaves the ticket in `doing`; a
# continued session moves it to `review`.
FINISH_WHEN_CONTINUED = """
if continued:
    text = text.replace('status: doing', 'status: review')
"""
# Acceptance criterion 3: a continued session sets the ticket to `blocked`.
BLOCK_WHEN_CONTINUED = """
if continued:
    text = text.replace('status: doing', 'status: blocked')
"""
# Acceptance criterion 2: the agent never changes the ticket.
NO_CHANGE = ""


def set_work_model(runner: RunnerRepo):
    config = runner.root / "chitty.toml"
    config.write_text(
        config.read_text().replace('setup = "true"', 'setup = "true"\nwork_model = "test/model-a"')
    )
    runner.git("add", "chitty.toml")
    runner.git("commit", "--quiet", "-m", "set work model")


def test_run_log_names_agent_and_model(runner: RunnerRepo):
    set_work_model(runner)
    ticket = runner.ticket()
    runner.write_fake(FINISH_WHEN_CONTINUED)
    runner.run("run", "--ticket", ticket)
    logs = list((runner.root / ".git/chitty/run").glob("*.log"))
    assert len(logs) == 1
    log = logs[0].read_text()
    agent = (runner.bindir / "fake-agent").resolve()
    for number in (1, 2):
        assert f"chitty run session {number}: agent {agent}, model test/model-a" in log


@pytest.mark.parametrize("configured", [True, False])
def test_stall_note_names_model(runner: RunnerRepo, configured: bool):
    if configured:
        set_work_model(runner)
    ticket = runner.ticket()
    runner.write_fake(NO_CHANGE)
    runner.run("run", "--ticket", ticket)
    shown = runner.json("show", ticket)
    assert shown["status"] == "error"
    note = str(shown["notes"]).split("Runner error (agent):")[-1]
    assert f"Model: {'test/model-a' if configured else 'agent default'}" in note


def test_status_changed_during_setup_does_not_start_agent(runner: RunnerRepo):
    """If the ticket's status changes while setup runs, the runner reports it and starts no agent,
    so finished work is not redone.
    """
    ticket = runner.ticket()
    runner.write_fake(NO_CHANGE)
    setup = runner.bindir / "finish-ticket"
    setup.write_text(
        f"#!{sys.executable}\n"
        "import subprocess\n"
        f"subprocess.run(['chitty', 'edit', {ticket!r}, '-s', 'review'], check=True)\n"
    )
    setup.chmod(setup.stat().st_mode | stat.S_IXUSR)
    config = runner.root / "chitty.toml"
    config.write_text(config.read_text().replace('setup = "true"', 'setup = "finish-ticket"'))
    runner.git("add", "chitty.toml")
    runner.git("commit", "--quiet", "-m", "finish during setup")

    result = runner.run("run", "--ticket", ticket)
    shown = runner.json("show", ticket)
    assert shown["status"] == "review"
    assert "Runner" not in str(shown["notes"])
    assert runner.invocations_seen() == []
    assert (
        f"{ticket} changed to `review` while the runner prepared it; not starting an agent"
        in result.stderr
    )
    assert result.stdout == f"{ticket}: doing → review\n"


def test_continued_session_finishes_ticket_left_in_doing(runner: RunnerRepo):
    """A session that ends with the ticket still `doing` is continued with `-c` and a continue
    prompt, so agents that stop early can finish.
    """
    ticket = runner.ticket()
    runner.write_fake(FINISH_WHEN_CONTINUED)
    runner.run("run", "--ticket", ticket)
    assert runner.json("show", ticket)["status"] == "review"
    seen = runner.invocations_seen()
    assert len(seen) == 2, seen
    assert "-c" not in seen[0]
    assert seen[1][-1] == "-c"
    assert "Continue working only on Chitty ticket " + ticket in seen[1][2]


def test_stall_without_commits_stops_and_leaves_todo(runner: RunnerRepo):
    """An agent that never commits anything leaves the ticket `todo` with no error note, so a broken
    agent setup does not mark tickets failed.
    """
    ticket = runner.ticket()
    fake = runner.bindir / "fake-agent"
    fake.write_text(
        f"#!{sys.executable}\nimport sys\nfrom pathlib import Path\n"
        f"with Path({str(runner.invocations)!r}).open('a') as stream:\n"
        "    stream.write(repr(sys.argv[1:]) + '\\n')\n"
    )
    fake.chmod(fake.stat().st_mode | stat.S_IXUSR)

    result = runner.run("run", "--ticket", ticket, exit_code=1)
    assert len(runner.invocations_seen()) == 3
    assert f"agent failed before committing anything; {ticket} left at todo" in result.stderr
    assert "with no new work committed" in result.stderr
    shown = runner.json("show", ticket)
    assert shown["status"] == "todo"
    assert "Runner error" not in str(shown["notes"])
    branch_ticket = subprocess.run(
        ["git", "show", f"{ticket.lower()}:chitty/tasks/{ticket}--continue-ticket.md"],
        cwd=runner.root,
        check=True,
        capture_output=True,
        text=True,
    ).stdout
    assert "status: todo" in branch_ticket
    assert "Runner error" not in branch_ticket


def test_unchanged_ticket_is_continued_once_then_fails(runner: RunnerRepo):
    """A ticket still `doing` after one continuation with no new commits goes to `error`, so a
    stuck agent cannot loop forever.
    """
    ticket = runner.ticket()
    runner.write_fake(NO_CHANGE)
    result = runner.run("run", "--ticket", ticket)
    assert result.stdout == f"{ticket}: doing → error\n"
    assert len(runner.invocations_seen()) == 3
    assert (
        f"{ticket} is still `doing` after 1 continuation with no new work "
        "committed; only committed changes are visible to `chitty run`"
        in str(runner.json("show", ticket)["notes"])
    )


def test_stalled_note_contains_only_last_session_output(runner: RunnerRepo):
    """The stall note quotes only the last session's output, so it shows the current problem."""
    ticket = runner.ticket()
    runner.write_fake('print("STALL_MARKER" if continued else "OLD_MARKER")')
    runner.run("run", "--ticket", ticket)
    assert runner.json("show", ticket)["status"] == "error"
    notes = str(runner.json("show", ticket)["notes"])
    note = notes[notes.rindex("Runner error (agent): ") :]
    assert "continuation with no new work committed" in note.splitlines()[0]
    output = note.split("Error output:", 1)[1]
    assert "last session: exit 0" in output
    assert "STALL_MARKER" in output
    assert "OLD_MARKER" not in output


def test_productive_sessions_continue(runner: RunnerRepo):
    """Sessions that commit new work are continued past five, since only stalls are limited."""
    ticket = runner.ticket()
    runner.write_fake(f"""
count = len(Path({str(runner.invocations)!r}).read_text().splitlines())
if count <= 7:
    name = f"work-{{count}}"
    Path(name).write_text(name)
    subprocess.run(["git", "add", name], check=True)
else:
    text = text.replace("status: doing", "status: review")
""")
    result = runner.run("run", "--ticket", ticket)
    assert result.stdout == f"{ticket}: doing → review\n"
    assert len(runner.invocations_seen()) == 8


def test_notes_are_not_progress(runner: RunnerRepo):
    """Adding a note does not count as progress, so an agent cannot dodge the stall limit by writing
    notes.
    """
    ticket = runner.ticket()
    runner.write_fake('subprocess.run(["chitty", "note", ticket, "idle"], check=True)')
    result = runner.run("run", "--ticket", ticket)
    assert result.stdout == f"{ticket}: doing → error\n"
    assert len(runner.invocations_seen()) == 3
    assert (
        f"{ticket} is still `doing` after 1 continuation with no new work "
        "committed; only committed changes are visible to `chitty run`"
        in str(runner.json("show", ticket)["notes"])
    )


def test_amended_commit_is_not_progress(runner: RunnerRepo):
    """Amending a commit does not count as new work, so rewriting history cannot dodge the stall
    limit.
    """
    ticket = runner.ticket()
    runner.write_fake("""
if not continued:
    Path("work").write_text("work")
    subprocess.run(["git", "add", "work"], check=True)
else:
    subprocess.run(["git", "commit", "--amend", "--no-edit", "--allow-empty"], check=True)
""")
    result = runner.run("run", "--ticket", ticket)
    assert result.stdout == f"{ticket}: doing → error\n"
    assert len(runner.invocations_seen()) == 4


def test_stalled_agent_is_asked_why_it_stopped(runner: RunnerRepo):
    ticket = runner.ticket()
    runner.write_fake(
        'if len(sys.argv) > 3 and "Stopped because:" in sys.argv[3]:\n'
        '    print("Stopped because: no fixture. Next step: add one")'
    )
    result = runner.run("run", "--ticket", ticket)
    assert result.stdout == f"{ticket}: doing → error\n"
    seen = runner.invocations_seen()
    assert len(seen) == 3
    assert seen[-1][-1] == "-c"
    assert "Stopped because:" in seen[-1][2]
    assert "Stopped because: no fixture. Next step: add one" in str(
        runner.json("show", ticket)["notes"]
    )


def test_reason_session_can_change_status(runner: RunnerRepo):
    ticket = runner.ticket()
    runner.write_fake(
        'if len(sys.argv) > 3 and "Stopped because:" in sys.argv[3]:\n'
        '    text = text.replace("status: doing", "status: blocked")'
    )
    result = runner.run("run", "--ticket", ticket)
    assert result.stdout == f"{ticket}: doing → blocked\n"
    assert len(runner.invocations_seen()) == 3


def test_stall_reason_not_given(runner: RunnerRepo):
    ticket = runner.ticket()
    runner.write_fake(NO_CHANGE)
    runner.run("run", "--ticket", ticket)
    assert runner.json("show", ticket)["status"] == "error"
    assert "Stopped because: (not given)" in str(runner.json("show", ticket)["notes"])


def test_command_without_prompt_is_not_continued(runner: RunnerRepo):
    """An `agent_command` without `{prompt}` cannot be continued, so a session that leaves `doing`
    goes straight to `error`.
    """
    runner.set_agent_command("fake-agent {mode} {id}")
    ticket = runner.ticket()
    runner.write_fake(NO_CHANGE)
    result = runner.run("run", "--ticket", ticket)
    assert result.stdout == f"{ticket}: doing → error\n"
    assert len(runner.invocations_seen()) == 1
    notes = str(runner.json("show", ticket)["notes"])
    assert "last session: exit 0 after" in notes[notes.rindex("Runner error (agent): ") :]
    assert "after 0 continuations with no new work committed" in str(
        runner.json("show", ticket)["notes"]
    )


def test_ticket_blocked_when_continued_ends_run_blocked(runner: RunnerRepo):
    """A continued session that blocks the ticket ends the run with the ticket `blocked`."""
    ticket = runner.ticket()
    runner.write_fake(BLOCK_WHEN_CONTINUED)
    runner.run("run", "--ticket", ticket)
    assert runner.json("show", ticket)["status"] == "blocked"
    assert len(runner.invocations_seen()) == 2
