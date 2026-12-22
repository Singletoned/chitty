"""Synchronize timeout tests with the subprocess output they assert on."""

import os
import time
from contextlib import contextmanager
from unittest import mock

from chitty import commands
from chitty import run as runner


class ReadyClock:
    def __init__(self, ready):
        self.ready = ready
        self.start = time.monotonic()
        self.ready_at = None

    def monotonic(self):
        now = time.monotonic()
        if self.ready_at is None:
            if self.ready():
                self.ready_at = now
            else:
                assert now - self.start < 30, "subprocess did not become ready"
                return self.start
        return self.start + now - self.ready_at

    def __getattr__(self, name):
        return getattr(time, name)


@contextmanager
def agent_timeout_after(ready):
    original = runner._run_agent

    def run(*args, **kwargs):
        clock = ReadyClock(lambda: ready(kwargs["log"]))
        with mock.patch.object(runner, "time", clock):
            return original(*args, **kwargs)

    with mock.patch.object(runner, "_run_agent", run):
        yield run


def log_contains(log, marker):
    return marker in os.pread(log.fileno(), os.fstat(log.fileno()).st_size, 0)


@contextmanager
def command_timeout_after(marker, script):
    subprocess = commands.subprocess

    class SubprocessProxy:
        def __getattr__(self, name):
            return getattr(subprocess, name)

        def Popen(self, *args, **kwargs):
            process = subprocess.Popen(*args, **kwargs)
            if str(script) not in args[0]:
                return process
            deadline = time.monotonic() + 30
            try:
                while not log_contains(kwargs["stdout"], marker):
                    assert process.poll() is None, "subprocess exited before becoming ready"
                    assert time.monotonic() < deadline, "subprocess did not become ready"
                    time.sleep(0.01)
            except BaseException:
                process.kill()
                process.wait()
                raise
            return process

    with mock.patch.object(commands, "subprocess", SubprocessProxy()):
        yield
