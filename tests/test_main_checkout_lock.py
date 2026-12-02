import subprocess
import sys
import threading
import time

import pytest

from tests.conftest import CliRepo

HOLDER = """import fcntl, os, sys, time
from pathlib import Path
path, held, release = map(Path, sys.argv[1:])
path.parent.mkdir(parents=True, exist_ok=True)
with path.open('w') as lock:
    fcntl.flock(lock, fcntl.LOCK_EX)
    held.write_text('held')
    deadline = time.monotonic() + 30
    while not release.exists() and time.monotonic() < deadline:
        time.sleep(0.05)
"""


@pytest.fixture
def main_checkout_lock_setup(cli: CliRepo):
    cli.run("init")
    git(cli, "init", "--quiet", "-b", "main")
    git(cli, "config", "user.email", "test@example.com")
    git(cli, "config", "user.name", "Test")
    config = cli.root / "chitty.toml"
    config.write_text(config.read_text().replace("autocommit = false", "autocommit = true"))
    cli.run("add", "One", "-d", "description")
    git(cli, "add", "--all")
    git(cli, "commit", "--quiet", "-m", "seed")


def git(cli: CliRepo, *args):
    return subprocess.run(
        ["git", *args], cwd=cli.root, capture_output=True, check=True, text=True
    ).stdout


def hold_lock(cli: CliRepo, request: pytest.FixtureRequest):
    held = cli.tmp / "held"
    release = cli.tmp / "release"
    lock = cli.root / ".git/chitty/run/main-checkout.lock"
    process = subprocess.Popen([sys.executable, "-c", HOLDER, str(lock), str(held), str(release)])
    deadline = time.monotonic() + 10
    while not held.exists() and process.poll() is None and time.monotonic() < deadline:
        time.sleep(0.05)
    assert held.exists(), "lock holder did not acquire lock"

    def stop_holder():
        release.touch()
        process.wait(timeout=10)

    request.addfinalizer(stop_holder)
    return release


@pytest.mark.usefixtures("main_checkout_lock_setup")
def test_main_checkout_write_waits_for_lock(cli: CliRepo, request: pytest.FixtureRequest):
    release = hold_lock(cli, request)
    previous = git(cli, "log", "-1", "--format=%s")
    process = subprocess.Popen(
        [
            sys.executable,
            "-c",
            "from chitty.cli import main; main()",
            "edit",
            "TASK-1",
            "--note",
            "waited",
        ],
        cwd=cli.root,
    )
    try:
        time.sleep(2)
        assert process.poll() is None
        assert git(cli, "log", "-1", "--format=%s") == previous
    finally:
        release.touch()
    assert process.wait(timeout=30) == 0
    assert git(cli, "log", "-1", "--format=%s").startswith("chitty: edit TASK-1")


@pytest.mark.usefixtures("main_checkout_lock_setup")
def test_ticket_worktree_write_does_not_wait(cli: CliRepo, request: pytest.FixtureRequest):
    worktree = cli.root / ".worktrees/task-1"
    worktree.parent.mkdir()
    git(cli, "worktree", "add", "-b", "task-1", str(worktree))
    hold_lock(cli, request)
    result = subprocess.run(
        [
            sys.executable,
            "-c",
            "from chitty.cli import main; main()",
            "edit",
            "TASK-1",
            "--note",
            "no wait",
        ],
        cwd=worktree,
        capture_output=True,
        text=True,
        timeout=10,
        check=False,
    )
    assert result.returncode == 0, result.stderr
    subject = subprocess.run(
        ["git", "log", "-1", "--format=%s"],
        cwd=worktree,
        capture_output=True,
        check=True,
        text=True,
    ).stdout
    assert subject.startswith("chitty: edit TASK-1")


NESTED = """import subprocess, sys
from pathlib import Path
from chitty.locks import main_checkout_lock
root, lock = Path(sys.argv[1]), sys.argv[2]
probe = ("import fcntl, sys\\nf = open(sys.argv[1], 'a')\\n"
         "try:\\n    fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)\\n    print('free')\\n"
         "except BlockingIOError:\\n    print('held')\\n")
def state():
    return subprocess.run([sys.executable, '-c', probe, lock], capture_output=True,
                          text=True, check=True).stdout.strip()
with main_checkout_lock(root):
    with main_checkout_lock(root):
        pass
    print('after inner:', state())
print('after outer:', state())
"""


def test_nested_entry_in_one_process_does_not_deadlock(cli: CliRepo):
    subprocess.run(["git", "init", "--quiet", "-b", "main"], cwd=cli.root, check=True)
    lock = cli.root / ".git/chitty/run/main-checkout.lock"
    result = subprocess.run(
        [sys.executable, "-c", NESTED, str(cli.root), str(lock)],
        check=False,
        capture_output=True,
        text=True,
        timeout=20,
    )
    assert result.stdout.splitlines() == ["after inner: held", "after outer: free"], result.stderr


def test_different_threads_are_serialized(cli: CliRepo):
    from chitty.locks import main_checkout_lock

    subprocess.run(["git", "init", "--quiet", "-b", "main"], cwd=cli.root, check=True)
    first_entered = threading.Event()
    release_first = threading.Event()
    second_entered = threading.Event()

    def first():
        with main_checkout_lock(cli.root):
            first_entered.set()
            assert release_first.wait(timeout=10)

    def second():
        with main_checkout_lock(cli.root):
            second_entered.set()

    first_thread = threading.Thread(target=first)
    second_thread = threading.Thread(target=second)
    first_thread.start()
    assert first_entered.wait(timeout=10)
    second_thread.start()
    try:
        assert not second_entered.wait(timeout=0.2)
    finally:
        release_first.set()
    first_thread.join(timeout=10)
    second_thread.join(timeout=10)
    assert not first_thread.is_alive()
    assert not second_thread.is_alive()
    assert second_entered.is_set()
