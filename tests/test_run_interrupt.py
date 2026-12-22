import signal
import subprocess
import sys
import threading
from concurrent.futures import ThreadPoolExecutor

import pytest

from chitty import commands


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
            if threading.current_thread() is threading.main_thread() and timeout
            else original_wait(self, timeout=timeout)
        ),
    )
    with pytest.raises(RuntimeError, match="wait failed"):
        commands.run_logged("check", f"{sys.executable} -c pass", tmp_path, 5)
    assert killed
