import subprocess
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from unittest import mock

import pytest

from chitty import git as chitty_git
from chitty import run
from chitty.import_backlog import import_directory
from chitty.store import Repo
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
    cli.run("add", "-s", "todo", "One", "-d", "description")
    git(cli, "add", "--all")
    git(cli, "commit", "--quiet", "-m", "seed")


def git(cli: CliRepo, *args):
    return subprocess.run(
        ["git", *args], cwd=cli.root, capture_output=True, check=True, text=True
    ).stdout


def hold_lock(cli: CliRepo, request: pytest.FixtureRequest, name: str = "main-checkout.lock"):
    held = cli.tmp / "held"
    release = cli.tmp / "release"
    lock = cli.root / ".git/chitty/run" / name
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
def test_worktree_git_waits_for_worktree_lock(cli: CliRepo, request: pytest.FixtureRequest):
    linked = make_worktree(cli, "linked")
    destination = cli.root / ".worktrees/new"
    release = hold_lock(cli, request, "worktree.lock")
    with ThreadPoolExecutor(max_workers=1) as executor:
        future = executor.submit(run.worktree_git, linked, "add", "--detach", str(destination))
        try:
            time.sleep(2)
            assert not future.done()
            assert not destination.exists()
        finally:
            release.touch()
        future.result(timeout=30)
    assert destination.is_dir()


@pytest.mark.usefixtures("main_checkout_lock_setup")
def test_main_checkout_write_waits_for_lock(cli: CliRepo, request: pytest.FixtureRequest):
    """A write in the main checkout waits for the main-checkout lock, so concurrent commands never
    interleave commits on `main`.
    """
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
    """Writes in a ticket worktree skip the main-checkout lock, so workers are not stalled by
    activity in the main checkout.
    """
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


PROBE = """import fcntl, sys
with open(sys.argv[1], 'a') as lock:
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        print('free')
    except BlockingIOError:
        print('held')
"""


def lock_state(cli: CliRepo) -> str:
    lock = cli.root / ".git/chitty/run/main-checkout.lock"
    return subprocess.run(
        [sys.executable, "-c", PROBE, str(lock)],
        check=True,
        capture_output=True,
        text=True,
    ).stdout.strip()


@pytest.mark.usefixtures("main_checkout_lock_setup")
def test_backlog_import_holds_lock_until_commit(cli: CliRepo):
    """Backlog import holds the lock from removing the sources until the commit, so the import lands
    as one commit.
    """
    git(cli, "rm", *[str(path) for path in (cli.root / "chitty/tasks").glob("*.md")])
    git(cli, "commit", "--quiet", "-m", "clear destination")
    source = cli.root / "backlog"
    tasks = source / "tasks"
    tasks.mkdir(parents=True)
    for number in (1, 2):
        (tasks / f"task-{number}.md").write_text(
            f"---\nid: TASK-{number}\ntitle: Legacy {number}\nstatus: To Do\n"
            "created_date: '2026-10-20'\n---\n\n## Description\n\nDescription.\n"
        )
    git(cli, "add", "backlog")
    git(cli, "commit", "--quiet", "-m", "legacy tasks")
    repo = Repo.open(cli.root)
    events = []
    remove_sources, commit = chitty_git.remove_sources, chitty_git.commit

    def remove_spy(*args, **kwargs):
        events.append(("remove", lock_state(cli)))
        return remove_sources(*args, **kwargs)

    def commit_spy(*args, **kwargs):
        events.append(("commit", lock_state(cli)))
        return commit(*args, **kwargs)

    with (
        mock.patch("chitty.git.remove_sources", side_effect=remove_spy),
        mock.patch("chitty.git.commit", side_effect=commit_spy),
    ):
        import_directory(source, repo, repo.default_context)
    assert events == [("remove", "held"), ("commit", "held")]
    assert lock_state(cli) == "free"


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
    """Re-entering the lock in one process does not deadlock and releases only at the outer exit, so
    locked helpers can call each other.
    """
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
    """Two threads in one process still take turns, so re-entry is per thread, not a hole for other
    threads.
    """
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


def make_worktree(cli: CliRepo, name: str) -> Path:
    path = cli.root / name
    git(cli, "worktree", "add", "-b", name, str(path))
    return path


def worktree_lock_path(worktree: Path) -> Path:
    result = subprocess.run(
        ["git", "rev-parse", "--absolute-git-dir"],
        cwd=worktree,
        capture_output=True,
        text=True,
        check=True,
    )
    return Path(result.stdout.strip()) / "chitty-write.lock"


@pytest.mark.usefixtures("main_checkout_lock_setup")
def test_linked_worktree_write_waits_for_its_lock(cli: CliRepo, request: pytest.FixtureRequest):
    cli.run("add", "-s", "todo", "Two", "-d", "description")
    worktree = make_worktree(cli, "worker")
    held, release = cli.tmp / "worker-held", cli.tmp / "worker-release"
    holder = subprocess.Popen(
        [sys.executable, "-c", HOLDER, str(worktree_lock_path(worktree)), str(held), str(release)]
    )
    request.addfinalizer(lambda: (release.touch(), holder.wait(timeout=10)))
    deadline = time.monotonic() + 10
    while not held.exists() and holder.poll() is None and time.monotonic() < deadline:
        time.sleep(0.05)
    assert held.exists()
    previous = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=worktree, text=True)
    command = [sys.executable, "-c", "from chitty.cli import main; main()", "edit"]
    process = subprocess.Popen([*command, "TASK-1", "--note", "first"], cwd=worktree)
    try:
        time.sleep(1)
        assert process.poll() is None
        assert (
            subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=worktree, text=True)
            == previous
        )
    finally:
        release.touch()
        process.wait(timeout=30)
    assert process.returncode == 0
    subprocess.run([*command, "TASK-2", "--note", "second"], cwd=worktree, check=True, timeout=30)
    for revision, task, note in [("HEAD~1", "TASK-1", "first"), ("HEAD", "TASK-2", "second")]:
        diff = subprocess.check_output(
            ["git", "show", "--format=", revision], cwd=worktree, text=True
        )
        assert task in diff and note in diff
        assert ("second" if note == "first" else "first") not in diff


@pytest.mark.usefixtures("main_checkout_lock_setup")
def test_worktree_locks_are_independent(cli: CliRepo):
    first, second = make_worktree(cli, "first"), make_worktree(cli, "second")
    entered = [threading.Event(), threading.Event()]
    release = threading.Event()

    def hold(path: Path, index: int):
        with Repo.open(path).write_lock():
            entered[index].set()
            assert release.wait(timeout=10)

    threads = [
        threading.Thread(target=hold, args=(path, i)) for i, path in enumerate((first, second))
    ]
    try:
        for thread in threads:
            thread.start()
        assert all(event.wait(timeout=5) for event in entered)
    finally:
        release.set()
        for thread in threads:
            thread.join(timeout=10)
    assert all(not thread.is_alive() for thread in threads)


@pytest.mark.usefixtures("main_checkout_lock_setup")
def test_worktree_lock_nested_entry(cli: CliRepo):
    worktree = make_worktree(cli, "nested")
    repo = Repo.open(worktree)
    entered = threading.Event()

    def contender():
        with Repo.open(worktree).write_lock():
            entered.set()

    thread = threading.Thread(target=contender)
    script = (
        "from pathlib import Path; import sys; from chitty.store import Repo; "
        "exec('with Repo.open(Path(sys.argv[1])).write_lock():\\n"
        ' print(\\"entered\\", flush=True)\')'
    )
    with repo.write_lock():
        with repo.write_lock():
            pass
        thread.start()
        process = subprocess.Popen(
            [sys.executable, "-c", script, str(worktree)], stdout=subprocess.PIPE, text=True
        )
        assert not entered.wait(timeout=0.2)
        time.sleep(0.5)
        assert process.poll() is None
    thread.join(timeout=10)
    stdout, _ = process.communicate(timeout=10)
    assert process.returncode == 0 and stdout.strip() == "entered"
    assert not thread.is_alive()
    assert entered.is_set()
