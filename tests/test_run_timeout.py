import json
import os
import subprocess
import sys
import tempfile
import time
from unittest.mock import patch

from chitty import config as config_module
from chitty.commands import terminate_process_tree
from chitty.config import load_repo_config
from chitty.run import _run_agent
from tests.conftest import CliRepo, RepoDirs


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
    cli.run("add", "Timeout test", "-d", "Exercise timeout")
    subprocess.run(["git", "add", "--all"], cwd=cli.root, check=True)
    subprocess.run(["git", "commit", "--quiet", "-m", "setup"], cwd=cli.root, check=True)

    bindir = cli.tmp / "bin"
    bindir.mkdir()
    pid_file = cli.tmp / "agent-pids"
    fake = bindir / "fake-agent"
    fake.write_text(
        "#!" + sys.executable + "\n"
        "import os, subprocess, sys, time\n"
        "print('TIMEOUT_MARKER', flush=True)\n"
        "child = subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(60)'])\n"
        f"open({str(pid_file)!r}, 'w').write(str(os.getpid()) + ' ' + str(child.pid))\n"
        "time.sleep(60)\n"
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
    with tempfile.TemporaryFile() as log:
        result = _run_agent(
            [sys.executable, "-c", script],
            cwd=repo.root,
            env=os.environ.copy(),
            timeout=1,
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


def test_patched_default_enforces_two_second_deadline(repo: RepoDirs):
    """The default agent timeout reaches the runner and stops an agent that overruns it."""
    with patch.object(config_module, "DEFAULT_AGENT_TIMEOUT", 2):
        timeout = load_repo_config(repo.root).agent_timeout
    with tempfile.TemporaryFile() as log:
        result = _run_agent(
            [sys.executable, "-c", "import time; time.sleep(60)"],
            cwd=repo.root,
            env=os.environ.copy(),
            timeout=timeout,
            log=log,
        )
    assert result.stderr == b"timed out"


def test_zero_timeout_waits_for_normal_completion(repo: RepoDirs):
    """An `agent_timeout` of 0 means no limit, so a slow agent is allowed to finish."""
    started = time.monotonic()
    with tempfile.TemporaryFile() as log:
        result = _run_agent(
            [sys.executable, "-c", "import time; time.sleep(3)"],
            cwd=repo.root,
            env=os.environ.copy(),
            timeout=0,
            log=log,
        )
    assert result.returncode == 0
    assert time.monotonic() - started >= 3
