import json
import os
import subprocess
import sys
import tempfile
import time
from unittest.mock import patch

from hypothesis import given
from hypothesis import strategies as st

from chitty.commands import terminate_process_tree
from chitty.run import _run_agent
from tests.conftest import CliRepo, RepoDirs
from tests.timeout_support import agent_timeout_after


def test_run_timeout_records_usage_and_exits_one(cli: CliRepo):
    """A timed-out agent is killed with its children, its output goes in the error note and its
    usage is still recorded.
    """
    config = cli.root / "chitty.toml"
    config.write_text(
        config.read_text()
        .replace(
            "autocommit = false",
            'autocommit = true\nsetup = "true"\nagent_timeout = 2\nproject = "timeout-test"',
        )
        .replace(
            'agent_command = "pi --chitty-{mode} {id}"',
            'agent_command = "fake-agent {mode} {id}"',
        )
    )
    subprocess.run(["git", "init", "--quiet", "-b", "main"], cwd=cli.root, check=True)
    subprocess.run(["git", "config", "user.email", "test@example.com"], cwd=cli.root, check=True)
    subprocess.run(["git", "config", "user.name", "Test"], cwd=cli.root, check=True)
    cli.run("add", "-s", "todo", "Timeout test", "-d", "Exercise timeout")
    subprocess.run(["git", "add", "--all"], cwd=cli.root, check=True)
    subprocess.run(["git", "commit", "--quiet", "-m", "setup"], cwd=cli.root, check=True)

    bindir = cli.tmp / "bin"
    bindir.mkdir()
    pid_file = cli.tmp / "agent-pids"
    fake = bindir / "fake-agent"
    # A shell script: Python can take longer than the timeout to start on a busy machine.
    fake.write_text(
        f"#!/bin/sh\necho TIMEOUT_MARKER\nsleep 60 &\necho $$ $! > '{pid_file}'\nwait\n"
    )
    fake.chmod(0o755)
    env = os.environ.copy()
    env["PATH"] = f"{bindir}:{env['PATH']}"
    with patch.dict(os.environ, env):
        result = cli.run("run", "--mode", "work")
    assert result.stdout == "TASK-1: doing → error\n"
    error = cli.run("show", "TASK-1").stdout
    assert "agent timed out after 2 seconds" in error
    assert "TIMEOUT_MARKER" in error
    usage = cli.tmp / "data/chitty/usage/timeout-test.jsonl"
    assert usage.exists()
    entries = [json.loads(line) for line in usage.read_text().splitlines()]
    assert len(entries) == 1
    agent, child = map(int, pid_file.read_text().split())
    for pid in (agent, child):
        state = subprocess.run(
            ["ps", "-o", "stat=", "-p", str(pid)],
            check=False,
            capture_output=True,
            text=True,
        ).stdout.strip()
        assert not state or state.startswith("Z")


def test_idle_agent_is_stopped_and_ticket_errors(cli: CliRepo):
    config = cli.root / "chitty.toml"
    config.write_text(
        config.read_text()
        .replace(
            "autocommit = false",
            'autocommit = true\nsetup = "true"\nagent_timeout = 60\nagent_idle_timeout = 2',
        )
        .replace(
            'agent_command = "pi --chitty-{mode} {id}"', 'agent_command = "fake-agent {mode} {id}"'
        )
    )
    subprocess.run(["git", "init", "--quiet", "-b", "main"], cwd=cli.root, check=True)
    subprocess.run(["git", "config", "user.email", "test@example.com"], cwd=cli.root, check=True)
    subprocess.run(["git", "config", "user.name", "Test"], cwd=cli.root, check=True)
    cli.run("add", "-s", "todo", "Idle test", "-d", "Exercise idle timeout")
    subprocess.run(["git", "add", "--all"], cwd=cli.root, check=True)
    subprocess.run(["git", "commit", "--quiet", "-m", "setup"], cwd=cli.root, check=True)
    bindir = cli.tmp / "bin"
    bindir.mkdir()
    pid_file = cli.tmp / "agent-pids"
    fake = bindir / "fake-agent"
    fake.write_text(f"#!/bin/sh\necho IDLE_MARKER\nsleep 60 &\necho $$ $! > '{pid_file}'\nwait\n")
    fake.chmod(0o755)
    started = time.monotonic()
    with (
        patch.dict(os.environ, {"PATH": f"{bindir}:{os.environ['PATH']}"}),
        patch("chitty.run.AGENT_POLL_SECONDS", 0.1),
    ):
        result = cli.run("run", "--mode", "work")
    assert time.monotonic() - started < 20
    assert result.stdout == "TASK-1: doing → error\n"
    error = cli.run("show", "TASK-1").stdout
    assert "agent made no progress for 2 seconds" in error
    assert "IDLE_MARKER" in error
    for pid in map(int, pid_file.read_text().split()):
        state = subprocess.run(
            ["ps", "-o", "stat=", "-p", str(pid)], check=False, capture_output=True, text=True
        ).stdout.strip()
        assert not state or state.startswith("Z")


def test_timeout_terminates_agent_and_child_but_preserves_process_group(repo: RepoDirs):
    """A timeout kills the agent and its children but not the runner's process group, so the runner
    survives to record the error.
    """
    record = repo.root / "pids"
    script = (
        "import os, subprocess, sys, time\n"
        "child = subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(60)'])\n"
        f"open({str(record)!r}, 'w').write("
        "str(os.getpid()) + ' ' + str(child.pid) + ' ' + str(os.getpgid(0)))\n"
        "time.sleep(60)\n"
    )
    started_group = os.getpgid(0)
    with agent_timeout_after(lambda log: record.exists()) as run, tempfile.TemporaryFile() as log:
        result = run(
            [sys.executable, "-c", script],
            cwd=repo.root,
            env=os.environ.copy(),
            timeout=1,
            idle_timeout=0,
            log=log,
        )
    assert result.stderr == b"timed out"

    agent, child, group = map(int, record.read_text().split())
    assert group == started_group
    for pid in (agent, child):
        result = subprocess.run(
            ["ps", "-o", "stat=", "-p", str(pid)],
            check=False,
            capture_output=True,
            text=True,
        )
        assert not result.stdout.strip() or result.stdout.strip().startswith("Z")


def test_descendant_gets_grace_period_after_agent_exits(repo: RepoDirs):
    """Stopping an agent gives its children time to handle `SIGTERM` before any `SIGKILL`."""
    marker = repo.root / "child-cleanup"
    ready = repo.root / "child-ready"
    stderr = repo.root / "agent-stderr.log"
    child_script = (
        "import signal, time\n"
        "def cleanup(signum, frame):\n"
        "    time.sleep(0.5)\n"
        f"    with open({str(marker)!r}, 'w') as f:\n"
        "        f.write('done')\n"
        "    raise SystemExit(0)\n"
        "signal.signal(signal.SIGTERM, cleanup)\n"
        f"with open({str(ready)!r}, 'w') as f:\n"
        "    f.write('ready')\n"
        "time.sleep(60)\n"
    )
    agent_script = (
        "import subprocess, sys, time\n"
        f"subprocess.Popen([sys.executable, '-c', {child_script!r}])\n"
        "time.sleep(60)\n"
    )
    with stderr.open("w") as log:
        process = subprocess.Popen([sys.executable, "-c", agent_script], cwd=repo.root, stderr=log)
        try:
            deadline = time.monotonic() + 10
            while not ready.exists() and time.monotonic() < deadline:
                if process.poll() is not None:
                    break
                time.sleep(0.02)
            assert ready.exists(), f"Child not ready; stderr: {stderr.read_text()}"
            terminate_process_tree(process)
            assert marker.exists(), "descendant cleanup was cut short by SIGKILL"
        finally:
            if process.poll() is None:
                terminate_process_tree(process)


def test_zero_timeout_waits_for_normal_completion(repo: RepoDirs):
    """An `agent_timeout` of 0 means no limit, so a slow agent is allowed to finish."""
    started = time.monotonic()
    with tempfile.TemporaryFile() as log:
        result = _run_agent(
            [sys.executable, "-c", "import time; time.sleep(3)"],
            cwd=repo.root,
            env=os.environ.copy(),
            timeout=0,
            idle_timeout=0,
            log=log,
        )
    assert result.returncode == 0
    assert time.monotonic() - started >= 3


@given(*(st.integers(min_value=0) for _ in range(4)))
def test_session_stop_follows_timeout_then_idle_limit(elapsed, idle, timeout, idle_timeout):
    from chitty.run import session_stop

    expected = (
        "timed out"
        if timeout and elapsed >= timeout
        else "idle"
        if idle_timeout and idle >= idle_timeout
        else None
    )
    assert session_stop(elapsed, idle, timeout, idle_timeout) == expected


def test_agent_changing_worktree_is_not_idle(repo: RepoDirs):
    subprocess.run(["git", "init", "--quiet"], cwd=repo.root, check=True)
    script = (
        "import time\n"
        "for i in range  (10):\n"
        "    open('activity', 'w').write(str(i))\n"
        "    time.sleep(0.5)\n"
    )
    started = time.monotonic()
    first_activity = None

    def clock():
        nonlocal first_activity
        if first_activity is None and (repo.root / "activity").exists():
            first_activity = time.monotonic()
        return started if first_activity is None else started + time.monotonic() - first_activity

    with (
        tempfile.TemporaryFile() as log,
        patch("chitty.run.AGENT_POLL_SECONDS", 0.1),
        patch("chitty.run.time") as runner_time,
    ):
        runner_time.monotonic.side_effect = clock
        result = _run_agent(
            [sys.executable, "-c", script],
            cwd=repo.root,
            env=os.environ.copy(),
            timeout=60,
            idle_timeout=2,
            log=log,
        )
    assert result.returncode == 0
    assert result.stderr != b"idle"
