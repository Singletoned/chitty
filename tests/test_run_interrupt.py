import json
import os
import signal
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor

import pytest

from chitty import commands, run
from tests.test_run_error_reporter import RunErrorReporterRepo


def test_run_logged_works_in_a_thread(tmp_path, monkeypatch):
    monkeypatch.setattr(commands, "ignore_run_log", lambda _: None)
    with ThreadPoolExecutor(max_workers=1) as pool:
        result = pool.submit(commands.run_logged, "check", f"{sys.executable} -c pass", tmp_path, 5)
        assert result.result() == 0


def test_signal_handlers_are_restored(tmp_path, monkeypatch):
    monkeypatch.setattr(commands, "ignore_run_log", lambda _: None)
    before = {sig: signal.getsignal(sig) for sig in (signal.SIGINT, signal.SIGTERM, signal.SIGHUP)}
    assert commands.run_logged("check", f"{sys.executable} -c pass", tmp_path, 5) == 0
    assert {sig: signal.getsignal(sig) for sig in before} == before
    with (tmp_path / "agent.log").open("w+b") as log:
        run._run_agent(
            [sys.executable, "-c", "pass"],
            cwd=tmp_path,
            env=os.environ.copy(),
            timeout=5,
            idle_timeout=0,
            log=log,
        )
        assert {sig: signal.getsignal(sig) for sig in before} == before

        def fail(*args):
            raise RuntimeError("session failed")

        monkeypatch.setattr(run, "session_stop", fail)
        monkeypatch.setattr(run, "AGENT_POLL_SECONDS", 0.05)
        with pytest.raises(RuntimeError, match="session failed"):
            run._run_agent(
                [sys.executable, "-c", "import time; time.sleep(60)"],
                cwd=tmp_path,
                env=os.environ.copy(),
                timeout=5,
                idle_timeout=0,
                log=log,
            )
        assert {sig: signal.getsignal(sig) for sig in before} == before


def test_exception_stops_command_tree(tmp_path, monkeypatch):
    monkeypatch.setattr(commands, "ignore_run_log", lambda _: None)
    killed = []
    original = commands.terminate_process_tree

    def stop(process):
        killed.append(process.pid)
        original(process)

    monkeypatch.setattr(commands, "terminate_process_tree", stop)
    original_wait = subprocess.Popen.wait
    monkeypatch.setattr(
        subprocess.Popen,
        "wait",
        lambda self, timeout=None: (
            (_ for _ in ()).throw(RuntimeError("wait failed"))
            if self.args == [sys.executable, "-c", "pass"] and timeout
            else original_wait(self, timeout=timeout)
        ),
    )
    before = {sig: signal.getsignal(sig) for sig in (signal.SIGINT, signal.SIGTERM, signal.SIGHUP)}
    with pytest.raises(RuntimeError, match="wait failed"):
        commands.run_logged("check", f"{sys.executable} -c pass", tmp_path, 5)
    assert killed
    assert {sig: signal.getsignal(sig) for sig in before} == before


@pytest.mark.parametrize("sig", [signal.SIGINT, signal.SIGTERM, signal.SIGHUP])
def test_managed_process_stops_tree(tmp_path, sig):
    ready = tmp_path / "ready"
    worker = tmp_path / "worker.py"
    worker.write_text(
        "import os, signal, subprocess, sys, time\n"
        "signal.signal(signal.SIGINT, signal.SIG_IGN)\n"
        "child = subprocess.Popen([sys.executable, '-c', "
        "'import signal,time; signal.signal(signal.SIGINT, signal.SIG_IGN); time.sleep(60)'])\n"
        f"with open({str(ready)!r} + '.tmp', 'w') as f: "
        "f.write('%s %s' % (os.getpid(), child.pid))\n"
        f"os.replace({str(ready)!r} + '.tmp', {str(ready)!r})\n"
        "time.sleep(60)\n"
    )
    supervisor = tmp_path / "supervisor.py"
    supervisor.write_text(
        "import subprocess, sys\n"
        "from chitty.commands import managed_process\n"
        f"p = subprocess.Popen([sys.executable, {str(worker)!r}])\n"
        "try:\n"
        "    with managed_process(p): p.wait()\n"
        "except KeyboardInterrupt:\n"
        "    sys.exit(130)\n"
    )
    proc = subprocess.Popen([sys.executable, str(supervisor)])
    pids = []
    try:
        deadline = time.monotonic() + 10
        while not ready.exists() and time.monotonic() < deadline:
            assert proc.poll() is None
            time.sleep(0.01)
        assert ready.exists()
        pids = [int(pid) for pid in ready.read_text().split()]
        assert len(pids) == 2
        os.kill(proc.pid, sig)
        assert proc.wait(timeout=10) == 130
        assert not commands.running_processes(pids)
    finally:
        if proc.poll() is None:
            proc.kill()
            proc.wait()
        for pid in pids:
            commands.signal_process(pid, signal.SIGKILL)


def run_interrupted_agent(cli, sig, second):
    case = RunErrorReporterRepo(cli.tmp, cli.root, cli.config_home)
    reporter, record = case.write_reporter()
    case.setup_repo(reporter)
    ready = cli.tmp / "agent-ready"
    agent = cli.tmp / "agent.py"
    child_ready = cli.tmp / "child-ready"
    terminated = cli.tmp / "agent-terminated"
    child_code = (
        "import signal,time; signal.signal(signal.SIGTERM, signal.SIG_IGN); "
        f"open({str(child_ready)!r}, 'w').close(); time.sleep(60)"
    )
    agent.write_text(
        "import os, signal, subprocess, sys, time\n"
        "signal.signal(signal.SIGINT, signal.SIG_IGN)\n"
        f"signal.signal(signal.SIGTERM, lambda *_: open({str(terminated)!r}, 'w').close())\n"
        f"child = subprocess.Popen([sys.executable, '-c', {child_code!r}])\n"
        f"while not os.path.exists({str(child_ready)!r}): time.sleep(0.01)\n"
        f"with open({str(ready)!r} + '.tmp', 'w') as f: "
        "f.write('%s %s' % (os.getpid(), child.pid))\n"
        f"os.replace({str(ready)!r} + '.tmp', {str(ready)!r})\n"
        "time.sleep(60)\n"
    )
    config = cli.root / "chitty.toml"
    config.write_text(
        config.read_text().replace(
            'agent_command = "false {mode} {id}"',
            f'agent_command = "{sys.executable} {agent} {{mode}} {{id}}"',
        )
    )
    case.git("add", "chitty.toml")
    case.git("commit", "-m", "configure agent")
    case.add_ticket()
    proc = subprocess.Popen(
        [sys.executable, "-c", "from chitty.cli import cli; cli()", "run", "--mode", "work"],
        cwd=cli.root,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    pids = []
    try:
        deadline = time.monotonic() + 30
        while not ready.exists() and time.monotonic() < deadline:
            assert proc.poll() is None, proc.communicate()
            time.sleep(0.02)
        assert ready.exists()
        pids = [int(pid) for pid in ready.read_text().split()]
        assert len(pids) == 2
        os.kill(proc.pid, sig)
        if second:
            deadline = time.monotonic() + 10
            while not terminated.exists() and time.monotonic() < deadline:
                assert proc.poll() is None
                time.sleep(0.01)
            assert terminated.exists()
            os.kill(proc.pid, signal.SIGTERM)
        _, stderr = proc.communicate(timeout=15)
        assert proc.returncode == 130, stderr
        assert b"interrupted during agent" in stderr
        message, context = json.loads(record.read_text())
        assert message == "interrupted during agent"
        assert json.loads(context)["phase"] == "agent"
        assert not commands.running_processes(pids)
    finally:
        if proc.poll() is None:
            proc.kill()
            proc.wait()
        for pid in pids:
            commands.signal_process(pid, signal.SIGKILL)


@pytest.mark.parametrize("sig", [signal.SIGINT, signal.SIGTERM, signal.SIGHUP])
def test_signal_stops_agent_tree(cli, sig):
    run_interrupted_agent(cli, sig, False)


def test_second_signal_still_stops_agent(cli):
    run_interrupted_agent(cli, signal.SIGTERM, True)


@pytest.mark.parametrize(
    ("phase", "sig"),
    [
        ("check", signal.SIGINT),
        ("check", signal.SIGTERM),
        ("check", signal.SIGHUP),
        ("setup", signal.SIGTERM),
    ],
)
def test_signal_stops_command_tree(cli, phase, sig):
    case = RunErrorReporterRepo(cli.tmp, cli.root, cli.config_home)
    case.setup_repo(None)
    ready = cli.tmp / "command-ready"
    command = cli.tmp / "command.py"
    command.write_text(
        "import os, signal, subprocess, sys, time\n"
        "signal.signal(signal.SIGINT, signal.SIG_IGN)\n"
        "child = subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(60)'])\n"
        f"with open({str(ready)!r} + '.tmp', 'w') as f: "
        "f.write('%s %s' % (os.getpid(), child.pid))\n"
        f"os.replace({str(ready)!r} + '.tmp', {str(ready)!r})\n"
        "time.sleep(60)\n"
    )
    config = cli.root / "chitty.toml"
    config.write_text(
        config.read_text().replace(
            f'{phase} = "true"',
            f'{phase} = "{sys.executable} {command}"',
        )
    )
    case.git("add", "chitty.toml")
    case.git("commit", "-m", "configure command")
    case.add_ticket()
    proc = subprocess.Popen(
        [sys.executable, "-c", "from chitty.cli import cli; cli()", "run", "--mode", "work"],
        cwd=cli.root,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    pids = []
    try:
        deadline = time.monotonic() + 30
        while not ready.exists() and time.monotonic() < deadline:
            assert proc.poll() is None, proc.communicate()
            time.sleep(0.02)
        assert ready.exists()
        pids = [int(pid) for pid in ready.read_text().split()]
        assert len(pids) == 2
        os.kill(proc.pid, sig)
        _, stderr = proc.communicate(timeout=15)
        assert proc.returncode == 130, stderr
        assert f"interrupted during {phase}".encode() in stderr
        assert not commands.running_processes(pids)
    finally:
        if proc.poll() is None:
            proc.kill()
            proc.wait()
        for pid in pids:
            commands.signal_process(pid, signal.SIGKILL)


def test_idle_check_error_stops_agent(tmp_path, monkeypatch):
    ready = tmp_path / "idle-ready"
    script = tmp_path / "idle-agent.py"
    script.write_text(
        "import os, subprocess, sys, time\n"
        "child = subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(60)'])\n"
        f"with open({str(ready)!r} + '.tmp', 'w') as f: "
        "f.write('%s %s' % (os.getpid(), child.pid))\n"
        f"os.replace({str(ready)!r} + '.tmp', {str(ready)!r})\n"
        "time.sleep(60)\n"
    )
    calls = 0

    def snapshot(cwd, log):
        nonlocal calls
        calls += 1
        if calls == 1:
            return (0, None, b"", ())
        deadline = time.monotonic() + 10
        while not ready.exists() and time.monotonic() < deadline:
            time.sleep(0.01)
        assert ready.exists()
        raise RuntimeError("idle check failed")

    monkeypatch.setattr(run, "_activity_snapshot", snapshot)
    monkeypatch.setattr(run, "AGENT_POLL_SECONDS", 0.1)
    pids = []
    try:
        with (
            (tmp_path / "agent.log").open("w+b") as log,
            pytest.raises(RuntimeError, match="idle check failed"),
        ):
            run._run_agent(
                [sys.executable, str(script)],
                cwd=tmp_path,
                env=os.environ.copy(),
                timeout=10,
                idle_timeout=10,
                log=log,
            )
        pids = [int(pid) for pid in ready.read_text().split()]
        assert len(pids) == 2
        assert not commands.running_processes(pids)
    finally:
        for pid in pids:
            commands.signal_process(pid, signal.SIGKILL)


def test_ignored_hangup_stays_ignored(cli):
    case = RunErrorReporterRepo(cli.tmp, cli.root, cli.config_home)
    case.setup_repo(None)
    ready, release = cli.tmp / "ready", cli.tmp / "release"
    agent = cli.tmp / "agent.py"
    agent.write_text(
        "import os, subprocess, sys, time\n"
        f"open({str(ready)!r}, 'w').close()\n"
        f"while not os.path.exists({str(release)!r}): time.sleep(0.01)\n"
        "subprocess.run(['chitty', 'edit', sys.argv[2], '-s', 'blocked', "
        "'--note', 'test'], check=True)\n"
    )
    config = cli.root / "chitty.toml"
    config.write_text(
        config.read_text().replace(
            'agent_command = "false {mode} {id}"',
            f'agent_command = "{sys.executable} {agent} {{mode}} {{id}}"',
        )
    )
    case.git("add", "chitty.toml")
    case.git("commit", "-m", "configure agent")
    case.add_ticket()
    proc = subprocess.Popen(
        [
            sys.executable,
            "-c",
            (
                "import signal; signal.signal(signal.SIGHUP, signal.SIG_IGN); "
                "from chitty.cli import cli; cli()"
            ),
            "run",
            "--mode",
            "work",
        ],
        cwd=cli.root,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    try:
        deadline = time.monotonic() + 30
        while not ready.exists() and time.monotonic() < deadline:
            assert proc.poll() is None, proc.communicate()
            time.sleep(0.02)
        assert ready.exists()
        os.kill(proc.pid, signal.SIGHUP)
        release.touch()
        stdout, stderr = proc.communicate(timeout=15)
        assert proc.returncode == 0, (stdout, stderr)
    finally:
        if proc.poll() is None:
            proc.kill()
            proc.wait()
