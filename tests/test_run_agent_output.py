import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import pytest

from chitty.run import _run_agent
from tests.conftest import RepoDirs
from tests.timeout_support import agent_timeout_after, log_contains


def call_agent(root: Path, function, script, log, timeout=10):
    return function(
        [sys.executable, "-c", script],
        cwd=root,
        env=os.environ.copy(),
        timeout=timeout,
        idle_timeout=0,
        log=log,
    )


def check_append_behavior(root: Path, function):
    outputs = (
        b"out-1\nerr-1\nout-2\nerr-2\nout-3\nerr-3\n\xff\ntail",
        b"",
        b"\xe2\x82",
    )
    scripts = (
        (
            "import sys\n"
            "for i in range(1, 4):\n"
            " print(f'out-{i}', flush=True)\n"
            " print(f'err-{i}', file=sys.stderr, flush=True)\n"
            "sys.stdout.buffer.write(b'\\xff\\ntail'); sys.stdout.flush()\n"
        ),
        "pass\n",
        "import sys; sys.stdout.buffer.write(b'\\xe2\\x82'); sys.stdout.flush()\n",
    )
    with tempfile.TemporaryFile() as log:
        log.write(b"earlier\n")
        log.seek(0)
        returned = [call_agent(root, function, script, log) for script in scripts]
        assert [result.returncode for result in returned] == [0, 0, 0]
        assert [result.stdout for result in returned] == list(outputs)
        log.seek(0)
        assert log.read() == b"earlier\n" + b"".join(outputs)


def test_output_is_appended_and_results_are_per_call(repo: RepoDirs, subtests: pytest.Subtests):
    """`_run_agent` appends output to the shared run log but returns only this call's bytes, even
    invalid UTF-8, so notes never repeat old sessions.
    """
    check_append_behavior(repo.root, _run_agent)

    def returns_whole_log(*args, **kwargs):
        result = _run_agent(*args, **kwargs)
        log = kwargs["log"]
        log.flush()
        log.seek(0)
        result.stdout = log.read()
        return result

    def does_not_seek_to_end(command, *, cwd, env, timeout, idle_timeout, log):
        log.flush()
        offset = log.tell()
        process = subprocess.Popen(command, cwd=cwd, env=env, stdout=log, stderr=subprocess.STDOUT)
        process.wait(timeout=timeout or None)
        end = os.fstat(log.fileno()).st_size
        log.seek(offset)
        return subprocess.CompletedProcess(
            command, process.returncode, stdout=log.read(end - offset)
        )

    for wrong in (returns_whole_log, does_not_seek_to_end):
        with (
            subtests.test(implementation=wrong.__name__),
            pytest.raises(AssertionError),
        ):
            check_append_behavior(repo.root, wrong)


def check_descendant_behavior(root: Path, function):
    pid_file = root / "descendant.pid"
    script = (
        "import subprocess, sys\n"
        "child = subprocess.Popen([sys.executable, '-c', "
        "'import time; time.sleep(4); print(\\\"LATE\\\", flush=True)'])\n"
        f"open({str(pid_file)!r}, 'w').write(str(child.pid))\n"
    )
    with tempfile.TemporaryFile() as log:
        log.write(b"earlier\n")
        pid = None
        try:
            started = time.monotonic()
            result = call_agent(root, function, script, log)
            assert time.monotonic() - started < 3
            assert b"LATE" not in result.stdout
            assert b"earlier" not in result.stdout
            pid = int(pid_file.read_text())
            deadline = time.monotonic() + 10
            while time.monotonic() < deadline:
                state = subprocess.run(
                    ["ps", "-o", "stat=", "-p", str(pid)],
                    check=False,
                    capture_output=True,
                    text=True,
                ).stdout.strip()
                if not state or state.startswith("Z"):
                    break
                time.sleep(0.05)
            else:
                pytest.fail("descendant did not exit")
            log.seek(0)
            assert b"LATE" in log.read()
        finally:
            if pid is None and pid_file.exists():
                pid = int(pid_file.read_text())
            if pid is not None:
                subprocess.run(["kill", "-9", str(pid)], check=False)


def test_descendant_does_not_hold_call_open(repo: RepoDirs):
    """`_run_agent` returns when the agent exits even if a child it spawned still runs, so a stray
    process cannot hang the runner.
    """
    check_descendant_behavior(repo.root, _run_agent)

    def waits_for_descendant(*args, **kwargs):
        result = _run_agent(*args, **kwargs)
        pid = int((repo.root / "descendant.pid").read_text())
        subprocess.run(["kill", "-0", str(pid)], check=False)
        deadline = time.monotonic() + 5
        while time.monotonic() < deadline:
            state = subprocess.run(
                ["ps", "-o", "stat=", "-p", str(pid)],
                check=False,
                capture_output=True,
                text=True,
            ).stdout.strip()
            if not state or state.startswith("Z"):
                break
            time.sleep(0.05)
        return result

    with pytest.raises(AssertionError):
        check_descendant_behavior(repo.root, waits_for_descendant)


def check_timeout_behavior(root: Path, function):
    with tempfile.TemporaryFile() as log:
        result = call_agent(
            root,
            function,
            "import time; print('TIMEOUT_MARKER', flush=True); time.sleep(60)",
            log,
            timeout=2,
        )
        assert result.stderr == b"timed out"
        assert b"TIMEOUT_MARKER" in result.stdout
        log.seek(0)
        assert b"TIMEOUT_MARKER" in log.read()


def test_timeout_retains_output(repo: RepoDirs):
    """A timed-out agent's output is kept in the result and the log, so the error note shows what it
    was doing.
    """
    with agent_timeout_after(lambda log: log_contains(log, b"TIMEOUT_MARKER")) as run:
        check_timeout_behavior(repo.root, run)

        def drops_timeout_output(*args, **kwargs):
            result = run(*args, **kwargs)
            result.stdout = b""
            return result

        with pytest.raises(AssertionError):
            check_timeout_behavior(repo.root, drops_timeout_output)
