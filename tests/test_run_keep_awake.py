import importlib
import subprocess
import sys
from collections.abc import Iterator
from contextlib import contextmanager

import pytest
from hypothesis import given
from hypothesis import strategies as st

from tests.conftest import RunnerRepo

run_module = importlib.import_module("chitty.run")


@given(pid=st.integers(min_value=1), caffeinate=st.booleans(), systemd=st.booleans())
def test_inhibitor_command(pid: int, caffeinate: bool, systemd: bool) -> None:
    found = {"caffeinate": caffeinate, "systemd-inhibit": systemd}
    command = run_module.inhibitor_command(found.__getitem__, pid)
    if caffeinate:
        assert command == ["caffeinate", "-i", "-w", str(pid)]
    elif systemd:
        assert command == [
            "systemd-inhibit",
            "--what=idle:sleep",
            "--who=chitty",
            "--why=chitty run",
            "tail",
            f"--pid={pid}",
            "-f",
            "/dev/null",
        ]
    else:
        assert command is None


def test_keep_awake_starts_and_stops(monkeypatch: pytest.MonkeyPatch) -> None:
    processes: list[subprocess.Popen[str]] = []
    popen = subprocess.Popen

    def start(*args, **kwargs):
        process = popen(*args, **kwargs)
        processes.append(process)
        return process

    monkeypatch.setattr(run_module.subprocess, "Popen", start)
    monkeypatch.setattr(
        run_module,
        "inhibitor_command",
        lambda found, pid: [sys.executable, "-c", "import time; time.sleep(60)"],
    )
    with run_module.keep_awake():
        assert processes[-1].poll() is None
    assert processes[-1].poll() is not None

    monkeypatch.setattr(
        run_module,
        "inhibitor_command",
        lambda found, pid: [sys.executable, "-c", "import sys; sys.exit(1)"],
    )
    with run_module.keep_awake():
        processes[-1].wait()
    monkeypatch.setattr(
        run_module, "inhibitor_command", lambda found, pid: ["/missing-chitty-inhibitor"]
    )
    with pytest.raises(FileNotFoundError), run_module.keep_awake():
        pass
    monkeypatch.setattr(run_module, "inhibitor_command", lambda found, pid: None)
    count = len(processes)
    with run_module.keep_awake():
        pass
    assert len(processes) == count


def test_run_keeps_awake_only_with_work(
    runner: RunnerRepo, monkeypatch: pytest.MonkeyPatch
) -> None:
    marker = runner.tmp / "awake"
    entries: list[str] = []

    @contextmanager
    def recorder() -> Iterator[None]:
        entries.append("enter")
        marker.touch()
        try:
            yield
            assert runner.invocations_seen()
        finally:
            marker.unlink()
            entries.append("exit")

    monkeypatch.setattr(run_module, "keep_awake", recorder)
    runner.run("run", exit_code=3)
    assert entries == []
    runner.ticket()
    runner.write_fake(
        f"assert Path({str(marker)!r}).exists()\n"
        "text = text.replace('status: doing', 'status: blocked')"
    )
    runner.run("run")
    assert entries == ["enter", "exit"]
