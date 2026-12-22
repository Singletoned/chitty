import json
import os
import signal
import stat
import subprocess
import sys
import time
from dataclasses import dataclass
from pathlib import Path
from unittest import mock

import pytest

from chitty.locks import holder, is_locked, run_lock
from tests.conftest import CliRepo, RunnerRepo
from tests.test_mcp import call


@pytest.mark.parametrize(("content", "pid"), [("", "unknown"), ("broken", "broken"), ("[]", "[]")])
def test_holder_with_unstructured_metadata(runner: RunnerRepo, content: str, pid: str):
    with run_lock(runner.root, "TASK-1", actor="plan-loop", mode="plan"):
        (runner.root / ".git/chitty/run/TASK-1.lock").write_text(content)
        record = holder(runner.root, "TASK-1")
        assert record is not None and record["pid"] == pid and not record["you"]


WAIT_SECONDS = 60
CLEANUP_SECONDS = 60
POLL_SECONDS = 0.05

# Records whether its ticket is locked, optionally waits for `go`, then moves
# the ticket on and commits, or exits 1 if `fail` exists.
AGENT = """\
import os
import subprocess, sys, time
from pathlib import Path
from chitty.locks import is_locked
mode, ticket, logs = sys.argv[1], sys.argv[2], Path(sys.argv[3])
(logs / f"{ticket}.locked").write_text(str(is_locked(Path.cwd(), ticket)))
(logs / f"{ticket}.started").touch()
if (logs / "capture").exists():
    result = subprocess.run(
        [sys.executable, "-c", "from chitty.cli import cli; cli()", "show", ticket, "--json"],
        capture_output=True,
        text=True,
        check=True,
    )
    (logs / f"{ticket}.running.json").write_text(result.stdout)
    (logs / f"{ticket}.actor").write_text(os.environ["CHITTY_ACTOR"])
if (logs / "wait").exists():
    deadline = time.monotonic() + 60
    while not (logs / "go").exists():
        if time.monotonic() > deadline:
            sys.exit("timed out waiting for go")
        time.sleep(0.05)
if (logs / "fail").exists():
    subprocess.run(["git", "commit", "--allow-empty", "--quiet", "-m", "agent"], check=True)
    sys.exit(1)
path = next(Path("chitty/tasks").glob(ticket + "--*.md"))
before, after = ("review", "done") if mode == "review" else ("doing", "review")
path.write_text(path.read_text().replace(f"status: {before}\\n", f"status: {after}\\n"))
subprocess.run(["git", "commit", "--quiet", "-am", "agent"], check=True)
"""

# The child retains the ticket lock descriptor and signals when its agent
# parent has exited, allowing the two lifetimes to be tested separately.
BACKGROUND_AGENT = (
    """\
import os, subprocess, sys, time
from pathlib import Path
logs = Path(sys.argv[3])
lock_stat = os.stat((logs / 'lock-path').read_text())
fds = []
for fd in range(3, 256):
    try:
        info = os.fstat(fd)
    except OSError:
        continue
    if (info.st_dev, info.st_ino) == (lock_stat.st_dev, lock_stat.st_ino):
        fds.append(fd)
child = """
    + repr("""import os, sys, time
from pathlib import Path
logs = Path(sys.argv[1])
parent = os.getppid()
fds = [int(fd) for fd in sys.argv[2:]]
for fd in fds:
    os.fstat(fd)
(logs / 'child-ready.tmp').write_text(str(len(fds)))
(logs / 'child-ready.tmp').rename(logs / 'child-ready')
while os.getppid() == parent:
    time.sleep(0.05)
(logs / 'agent-exited').touch()
while not (logs / 'child-go').exists():
    time.sleep(0.05)
(logs / 'child-exited').touch()
""")
    + """
subprocess.Popen([sys.executable, '-c', child, str(logs), *map(str, fds)], pass_fds=fds,
                 stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
while not (logs / 'child-ready').exists():
    time.sleep(0.05)
(logs / 'agent-ready').touch()
if (logs / 'wait-agent').exists():
    while not (logs / 'agent-go').exists():
        time.sleep(0.05)
"""
    + AGENT
)

HOLDER = """\
import sys
from pathlib import Path
from chitty.locks import run_lock
with run_lock(Path(sys.argv[1]), sys.argv[2], actor="holder", mode="work"):
    print("held", flush=True)
    sys.stdin.read()
"""


@dataclass
class RunLock(CliRepo):
    logs: Path

    def git(self, *args: str) -> str:
        return subprocess.run(
            ["git", *args], cwd=self.root, capture_output=True, check=True, text=True
        ).stdout

    def add(self, title: str) -> str:
        return self.run("add", "-s", "todo", title, "-d", "Description.").stdout.split()[1]

    def add_review(self, title: str) -> str:
        ticket = self.add(title)
        self.run("edit", ticket, "-s", "doing")
        self.run("edit", ticket, "-s", "review")
        self.git("branch", ticket.lower())
        return ticket

    def wait_for(self, *paths: Path, processes: tuple[subprocess.Popen[str], ...] = ()) -> None:
        deadline = time.monotonic() + WAIT_SECONDS
        while not all(path.exists() for path in paths):
            exited = any(process.poll() is not None for process in processes)
            if exited or time.monotonic() >= deadline:
                for process in processes:
                    if process.poll() is None:
                        process.kill()
                details = []
                for process in processes:
                    stdout, stderr = process.communicate(timeout=CLEANUP_SECONDS)
                    details.append(
                        f"exit code: {process.returncode}\nstdout:\n{stdout}\nstderr:\n{stderr}"
                    )
                reason = "process exited" if exited else "timed out"
                raise AssertionError(f"{reason} waiting for {paths}\n" + "\n".join(details))
            time.sleep(POLL_SECONDS)


@pytest.fixture
def lock(cli: CliRepo, monkeypatch: pytest.MonkeyPatch) -> RunLock:
    logs = cli.tmp / "logs"
    logs.mkdir()
    agent = cli.tmp / "bin" / "fake"
    agent.parent.mkdir()
    agent.write_text("#!" + sys.executable + "\n" + AGENT)
    agent.chmod(agent.stat().st_mode | stat.S_IXUSR)
    monkeypatch.setenv("PATH", f"{agent.parent}:{os.environ['PATH']}")
    config = cli.root / "chitty.toml"
    config.write_text(
        config.read_text()
        .replace("autocommit = false", 'autocommit = true\nsetup = "true"')
        .replace(
            'agent_command = "pi --chitty-{mode} {id}"',
            f'agent_command = "fake {{mode}} {{id}} {logs}"',
        )
    )
    result = RunLock(cli.tmp, cli.root, cli.config_home, logs)
    result.git("init", "--quiet", "-b", "main")
    result.git("config", "user.email", "test@example.com")
    result.git("config", "user.name", "Test")
    result.git("add", "chitty.toml")
    result.git("commit", "--quiet", "-m", "configure")
    result.run("init")
    result.git("add", "--all")
    result.git("commit", "--allow-empty", "--quiet", "-m", "setup")
    return result


def test_the_lock_is_free_once_its_holder_is_killed(lock: RunLock, request: pytest.FixtureRequest):
    """A run lock is released when its process is killed, so a crashed runner never strands a
    ticket.
    """
    holder = subprocess.Popen(
        [sys.executable, "-c", HOLDER, str(lock.root), "TASK-1"],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        text=True,
    )
    request.addfinalizer(holder.wait)
    assert holder.stdout is not None
    assert holder.stdout.readline() == "held\n"
    assert is_locked(lock.root, "TASK-1")
    assert not is_locked(lock.root, "TASK-2")

    holder.send_signal(signal.SIGKILL)
    holder.wait()
    assert holder.stdin is not None and holder.stdout is not None
    holder.stdin.close()
    holder.stdout.close()

    assert not is_locked(lock.root, "TASK-1")


def test_show_and_list_report_the_lock_record(lock: RunLock):
    """`show` and `list` report who holds a run lock and in what mode, and still cope with a lock
    file that holds only a process ID.
    """
    ticket = lock.add("Visible")

    with run_lock(lock.root, ticket, actor="alice", mode="review"):
        record = lock.json("show", ticket)["running"]
        assert record["actor"] == "alice"
        assert record["mode"] == "review"
        assert record["pid"] == os.getpid()
        assert "running: review by alice, process" in lock.run("show", ticket).stdout
        assert "🏃  Visible" in lock.run("list").stdout

        lock_path = next((lock.root / ".git/chitty/run").glob(f"{ticket}.lock"))
        lock_path.write_text("12345\n")
        assert lock.json("show", ticket)["running"] == {"pid": "12345", "you": False}
        assert "running: process 12345" in lock.run("show", ticket).stdout


def test_show_says_when_the_lock_is_its_own(lock: RunLock):
    """`show` marks a lock held under the caller's `CHITTY_ACTOR` as `you`, so an agent can tell its
    own run from another one.
    """
    ticket = lock.add("Mine")

    with run_lock(lock.root, ticket, actor="lively-adder", mode="work"):
        with mock.patch.dict(os.environ, {"CHITTY_ACTOR": "lively-adder"}):
            shown = lock.run("show", ticket).stdout
            record = lock.json("show", ticket)["running"]
        assert "running: you (lively-adder, work," in shown
        assert record["you"] is True

        with mock.patch.dict(os.environ, {"CHITTY_ACTOR": "other-name"}):
            shown = lock.run("show", ticket).stdout
            record = lock.json("show", ticket)["running"]
        assert "running: work by lively-adder," in shown
        assert record["you"] is False

        with mock.patch.dict(os.environ):
            del os.environ["CHITTY_ACTOR"]
            record = lock.json("show", ticket)["running"]
        assert record["you"] is False

    assert lock.json("show", ticket)["running"] is None


def test_mcp_show_says_when_the_lock_is_its_own(lock: RunLock):
    """MCP `show` marks the caller's own lock as `you`, matching the CLI."""
    ticket = lock.add("Mine over MCP")

    with run_lock(lock.root, ticket, actor="lively-adder", mode="work"):
        with mock.patch.dict(os.environ, {"CHITTY_ACTOR": "lively-adder"}):
            assert call("show", id=ticket)["running"]["you"] is True
        with mock.patch.dict(os.environ, {"CHITTY_ACTOR": "other-name"}):
            assert call("show", id=ticket)["running"]["you"] is False


def test_next_skips_a_locked_ticket_and_run_ticket_refuses_it(lock: RunLock):
    """`chitty next` skips a locked ticket and `run --ticket` refuses it, so two runners never work
    the same ticket.
    """
    first = lock.add("First")
    second = lock.add("Second")

    with run_lock(lock.root, first, actor="test", mode="work"):
        assert lock.run("next").stdout == f"work {second}\n"
        refused = lock.run("run", "--ticket", first, exit_code=1)
        assert f"{first} is being run by process {os.getpid()}" in refused.stderr
        with run_lock(lock.root, second, actor="test", mode="work"):
            lock.run("next", exit_code=3)

    assert lock.run("next").stdout == f"work {first}\n"
    assert not (lock.logs / f"{first}.started").exists()


def test_agent_can_read_its_running_record(lock: RunLock):
    """The runner holds the lock while its agent runs and passes the same actor, so the agent sees
    its own running record.
    """
    ticket = lock.add("Captured")
    (lock.logs / "capture").touch()

    lock.run("run", "--ticket", ticket)

    record = json.loads((lock.logs / f"{ticket}.running.json").read_text())["running"]
    assert record["actor"] == (lock.logs / f"{ticket}.actor").read_text()
    assert record["mode"] == "work"


def test_a_run_holds_the_lock_and_frees_it_however_it_ends(lock: RunLock):
    """A run holds the ticket's lock while the agent works and frees it on success, failure or
    interrupt, so no ending leaves a stale lock.
    """
    succeeded = lock.add("Succeeds")
    assert lock.run("run").stdout.splitlines()[-1] == f"{succeeded}: doing → review"
    assert (lock.logs / f"{succeeded}.locked").read_text() == "True"
    assert not is_locked(lock.root, succeeded)

    failed = lock.add("Fails")
    (lock.logs / "fail").touch()
    lock.run("run", "--ticket", failed)
    assert (lock.logs / f"{failed}.locked").read_text() == "True"
    assert not is_locked(lock.root, failed)
    (lock.logs / "fail").unlink()

    with mock.patch("chitty.git.rebase_onto", side_effect=KeyboardInterrupt):
        lock.run("run", "--ticket", succeeded, exit_code=130)
    assert not is_locked(lock.root, succeeded)


def test_wait_for_reports_exited_process(lock: RunLock):
    process = subprocess.Popen(
        [sys.executable, "-c", "import sys; print('boom', file=sys.stderr); sys.exit(1)"],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    started = time.monotonic()
    try:
        with pytest.raises(AssertionError) as error:
            lock.wait_for(lock.logs / "never", processes=(process,))
        assert time.monotonic() - started < 10
        assert "boom" in str(error.value)
        assert "exit code: 1" in str(error.value)
    finally:
        if process.poll() is None:
            process.kill()
        process.communicate(timeout=WAIT_SECONDS)


def test_wait_for_timeout_kills_and_reports_running_process(
    lock: RunLock, monkeypatch: pytest.MonkeyPatch
):
    process = subprocess.Popen(
        [sys.executable, "-c", "import time; time.sleep(60)"],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    try:
        monkeypatch.setattr("tests.test_run_lock.WAIT_SECONDS", 0.1)
        with mock.patch.object(process, "communicate", wraps=process.communicate) as communicate:
            with pytest.raises(AssertionError, match="timed out") as error:
                lock.wait_for(lock.logs / "never", processes=(process,))
            communicate.assert_called_once()
            assert communicate.call_args.kwargs["timeout"] > 0.1
        assert f"exit code: {process.returncode}" in str(error.value)
        assert "stdout:\n" in str(error.value)
        assert "stderr:\n" in str(error.value)
        assert process.returncode is not None
        assert process.communicate(timeout=1) == ("", "")
    finally:
        if process.poll() is None:
            process.kill()
        process.communicate(timeout=10)


def test_concurrent_reviewers_take_different_tickets(lock: RunLock):
    """Two reviewers started together take different tickets and a third reports none left, so
    parallel runners do not collide.
    """
    tickets = {lock.add_review("Review one"), lock.add_review("Review two")}
    (lock.logs / "wait").touch()
    command = [sys.executable, "-c", "from chitty.cli import cli; cli()", "run"]
    reviewers = [
        subprocess.Popen(
            [*command, "--mode", "review"],
            cwd=lock.root,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
        )
        for _ in tickets
    ]
    try:
        lock.wait_for(
            *(lock.logs / f"{ticket}.started" for ticket in tickets), processes=tuple(reviewers)
        )
        idle = lock.run("run", "--mode", "review", exit_code=3)
        assert idle.stderr.endswith("no next ticket for --mode review\n2 running\n")
    finally:
        (lock.logs / "go").touch()
        outputs = [reviewer.communicate(timeout=WAIT_SECONDS) for reviewer in reviewers]

    for reviewer, (_, stderr) in zip(reviewers, outputs, strict=True):
        assert reviewer.returncode == 0, stderr
    assert sorted(stdout.splitlines()[-1] + "\n" for stdout, _ in outputs) == sorted(
        f"{ticket}: review → done\n" for ticket in tickets
    )


def background_agent(lock: RunLock, ticket: str) -> None:
    (lock.logs / "lock-path").write_text(str(lock.root / ".git/chitty/run" / f"{ticket}.lock"))
    agent = lock.tmp / "bin" / "fake"
    agent.write_text("#!" + sys.executable + "\n" + BACKGROUND_AGENT)


def test_agent_keeps_lock_after_runner_is_killed(lock: RunLock):
    ticket = lock.add("Surviving agent")
    background_agent(lock, ticket)
    (lock.logs / "wait-agent").touch()
    runner = subprocess.Popen(
        [sys.executable, "-c", "from chitty.cli import cli; cli()", "run", "--ticket", ticket],
        cwd=lock.root,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    try:
        lock.wait_for(lock.logs / "agent-ready", processes=(runner,))
        runner.kill()
        runner.communicate(timeout=WAIT_SECONDS)
        assert is_locked(lock.root, ticket)
        assert (lock.logs / "child-ready").read_text() == "1"
        refused = lock.run("run", "--ticket", ticket, exit_code=1)
        assert f"{ticket} is being run by process {runner.pid}" in refused.stderr
        (lock.logs / "agent-go").touch()
        lock.wait_for(lock.logs / "agent-exited")
        assert is_locked(lock.root, ticket)
        refused = lock.run("run", "--ticket", ticket, exit_code=1)
        assert f"{ticket} is being run by process {runner.pid}" in refused.stderr
        (lock.logs / "child-go").touch()
        lock.wait_for(lock.logs / "child-exited")
        deadline = time.monotonic() + WAIT_SECONDS
        while is_locked(lock.root, ticket) and time.monotonic() < deadline:
            time.sleep(POLL_SECONDS)
        assert not is_locked(lock.root, ticket)
    finally:
        (lock.logs / "agent-go").touch()
        (lock.logs / "child-go").touch()
        if runner.poll() is None:
            runner.kill()
        runner.communicate(timeout=CLEANUP_SECONDS)


@pytest.mark.parametrize("failed", [False, True])
def test_background_process_does_not_keep_lock(lock: RunLock, failed: bool):
    ticket = lock.add("Background child")
    background_agent(lock, ticket)
    if failed:
        (lock.logs / "fail").touch()
    try:
        lock.run("run", "--ticket", ticket)
        lock.wait_for(lock.logs / "agent-exited")
        assert (lock.logs / "child-ready").read_text() == "1"
        assert not (lock.logs / "child-exited").exists()
        assert not is_locked(lock.root, ticket)
    finally:
        (lock.logs / "child-go").touch()
        lock.wait_for(lock.logs / "child-exited")
