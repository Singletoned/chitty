import os
import shlex
import sys
from datetime import UTC, datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import patch

import pytest
from hypothesis import example, given
from hypothesis import strategies as st

from chitty import locks
from chitty.ids import TaskId
from chitty.run import log_path
from tests import support
from tests.conftest import CliRepo
from tests.timeout_support import agent_timeout_after, log_contains


@given(
    st.text(alphabet="abc012 ", min_size=1),
    st.text(alphabet="abc012/", min_size=1),
    st.text(alphabet="abc012", min_size=1).map(lambda name: Path("/") / name),
    st.lists(st.text(alphabet="abc012 ", max_size=30), max_size=60).map("\n".join),
)
def test_tail_and_paths(reason, check_log, logs, output):
    """The failing-check message names the reason, check log and logs folder and ends with the last
    30 lines of output, so the cause is visible without opening a file.
    """
    from chitty.run import main_check_failure_message

    message = main_check_failure_message(reason, check_log, logs, output)
    first, separator, tail = message.partition("\n\n")
    assert "main fails the check" in first
    assert first == (f"main fails the check ({reason}; output in `{check_log}`, saved in `{logs}`)")
    assert f"`{check_log}`" in first
    assert f"`{logs}`" in first
    if output.splitlines():
        assert separator == "\n\n"
        assert tail.split("\n") == output.splitlines()[-30:]
    else:
        assert separator == ""


@given(
    st.text(alphabet="abc012", min_size=1, max_size=8),
    st.text(alphabet="ABC", min_size=1, max_size=4),
    st.one_of(st.integers(1, 9999), st.text(alphabet="ABC012", max_size=5).map("A".__add__)),
    st.datetimes(min_value=datetime(2, 1, 1), max_value=datetime(9998, 12, 31)),
    st.integers(-720, 720),
)
def test_utc_filename(directory, prefix, suffix, instant, offset):
    """Run log names use a UTC timestamp whatever the local zone, so names sort by time and match
    across machines.
    """
    common = Path("/") / directory
    task_id = TaskId(prefix, suffix)
    utc = instant.replace(tzinfo=UTC)
    aware = utc.astimezone(timezone(timedelta(minutes=offset)))
    stamp = (
        utc.isoformat(timespec="microseconds")
        .split("+")[0]
        .translate(str.maketrans("", "", "-:T."))
    )
    assert log_path(common, task_id, aware) == common / f"chitty/run/{task_id}-{stamp}Z.log"


@given(
    st.text(alphabet="ABC", min_size=1, max_size=4),
    st.one_of(st.integers(1, 9999), st.text(alphabet="ABC012", max_size=5).map("A".__add__)),
    st.datetimes(min_value=datetime(2000, 1, 1), max_value=datetime(9000, 1, 1)),
    st.sampled_from([timedelta(days=29), timedelta(days=30), timedelta(days=30, seconds=1)]),
    st.booleans(),
    st.sampled_from(["valid", "lock", "lower", "unicode", "stamp"]),
)
@example("TASK", 1, datetime(2026, 1, 31), timedelta(days=31), False, "lower")
def test_should_prune_log_properties(prefix, suffix, instant, age, locked, kind):
    """Only well-formed ticket logs older than 30 days whose ticket is not locked are pruned, so no
    live or unrelated file is deleted.
    """
    from chitty.run import should_prune_log

    task = TaskId(prefix, suffix)
    now = instant.replace(tzinfo=UTC)
    name = log_path(Path("/git"), task, now).name
    if kind == "lock":
        name = name.removesuffix(".log") + ".lock"
    elif kind == "lower":
        name = f"{str(task).lower()}-{name.rsplit('-', 1)[1]}"
    elif kind == "unicode":
        name = f"{task}-" + "١" * 20 + "Z.log"
    elif kind == "stamp":
        name = f"{task}-123Z.log"
    assert should_prune_log(name, now - age, now, {str(task)} if locked else set()) == (
        kind == "valid" and not locked and age > timedelta(days=30)
    )


def test_small_year():
    """Years below 1000 are zero-padded in log names, so every stamp has the same width."""
    assert log_path(Path("/git"), TaskId("TASK", 1), datetime(9, 1, 2, tzinfo=UTC)) == Path(
        "/git/chitty/run/TASK-1-00090102000000000000Z.log"
    )


class RunLogRepo(CliRepo):
    def git(self, *args: str) -> str:
        return support.git(self.root, *args)

    def init_git(self) -> None:
        support.init_git(self.root)

    def commit(self) -> None:
        support.commit_all(self.root)

    def fixture(self, body: str, *, setup="true", timeout=0):
        script = self.tmp / "agent.py"
        script.write_text("import subprocess, sys, time\nfrom pathlib import Path\n" + body)
        config = self.root / "chitty.toml"
        config.write_text(
            config.read_text()
            .replace(
                "autocommit = false",
                f'autocommit = true\nsetup = "{setup}"\nagent_timeout = {timeout}',
            )
            .replace(
                "pi --chitty-{mode} {id}",
                f"{shlex.quote(sys.executable)} {shlex.quote(str(script))} {{prompt}}",
            )
        )
        self.init_git()
        self.run("init")
        self.commit()
        return self.json("add", "Subject", "-d", "Fixture.", "-s", "todo")

    def one_log(self, result):
        lines = [
            line.removeprefix("log: ")
            for line in result.stderr.splitlines()
            if line.startswith("log: ")
        ]
        assert len(lines) == 1, result.stderr
        path = self.root / Path(lines[0])
        directory = self.root / ".git/chitty/run"
        assert list(directory.glob("*.log")) == [path]
        assert path.parent == directory
        return path.read_text()

    def assert_error_log(self, ticket, result, marker):
        content = self.one_log(result)
        lines = [
            line.removeprefix("log: ")
            for line in result.stderr.splitlines()
            if line.startswith("log: ")
        ]
        path = self.root / Path(lines[0])
        assert path.is_absolute()
        task = self.json("show", ticket)
        assert task["status"] == "error"
        assert f"Log: `{path}`" in task["notes"]
        assert marker in content

    def check_creation_failure(self, *, collision: bool):
        ticket = self.fixture("print('unexpected')\n")
        folder = self.root / ".git/chitty/run"
        if not collision:
            # Keep the runner's own lock directory usable.
            folder /= "blocked"
        path = folder / "occupied.log"
        if collision:
            folder.mkdir(parents=True, exist_ok=True)
            path.write_bytes(b"keep me")
            sentinel = path
        else:
            folder.parent.mkdir(parents=True, exist_ok=True)
            folder.write_bytes(b"keep me")
            sentinel = folder
        head = self.git("rev-parse", "HEAD")
        task = Path(ticket["path"])
        before = task.read_bytes()
        with patch("chitty.run.log_path", return_value=path):
            result = self.run("run", "--ticket", ticket["id"], exit_code=1)
        assert str(path) in result.stderr
        assert not any(line.startswith("log: ") for line in result.stderr.splitlines())
        assert sentinel.read_bytes() == b"keep me"
        assert self.git("rev-parse", "HEAD") == head
        assert task.read_bytes() == before
        assert self.git("branch", "--list", "task-1") == ""
        assert not (self.root / ".worktrees/task-1").exists()


@pytest.fixture
def logs(cli: CliRepo) -> RunLogRepo:
    case = RunLogRepo(cli.tmp, cli.root, cli.config_home)
    return case


def test_prune_old_logs_on_run(logs: RunLogRepo):
    """`chitty run` deletes only old ticket logs and keeps recent, locked and unrelated files, so
    the log folder stays small without losing live logs.
    """
    ticket = logs.fixture("print('agent')\n")["id"]
    directory = logs.root / ".git/chitty/run"
    directory.mkdir(parents=True, exist_ok=True)
    now = datetime(2026, 1, 31, tzinfo=UTC)
    old = now - timedelta(days=31)
    recent = now - timedelta(days=29)
    boundary = now - timedelta(days=30)

    class FrozenDatetime(datetime):
        @classmethod
        def now(cls, tz=None):
            return now.astimezone(tz)

    files = {
        "old": log_path(logs.root / ".git", TaskId("TASK", 3), old),
        "locked": log_path(logs.root / ".git", TaskId("TASK", 2), old),
        "recent": log_path(logs.root / ".git", TaskId("TASK", 4), recent),
        "boundary": log_path(logs.root / ".git", TaskId("TASK", 5), boundary),
        "other": directory / "other.log",
        "lock": directory / "other.lock",
    }
    for key, path in files.items():
        path.touch()
        stamp = {"recent": recent, "boundary": boundary}.get(key, old)
        os.utime(path, (stamp.timestamp(), stamp.timestamp()))
    with (
        locks.run_lock(logs.root, "TASK-2", actor="test", mode="work"),
        patch("chitty.run.datetime", FrozenDatetime),
    ):
        logs.run("run", "--ticket", ticket, exit_code=1)
    assert not files["old"].exists()
    for key in ("locked", "recent", "boundary", "other", "lock"):
        assert files[key].exists(), key


def test_prune_warns_and_continues_on_unlink_error(logs: RunLogRepo):
    """A log that cannot be deleted gives a warning and the run carries on, so housekeeping never
    blocks work.
    """
    logs.fixture("print('agent')\n")
    directory = logs.root / ".git/chitty/run"
    directory.mkdir(parents=True, exist_ok=True)
    path = log_path(logs.root / ".git", TaskId("TASK", 3), datetime.now(UTC))
    path.touch()
    old = (datetime.now(UTC) - timedelta(days=31)).timestamp()
    os.utime(path, (old, old))
    original = Path.unlink

    def fail_one(target, *args, **kwargs):
        if target == path:
            raise OSError("injected failure")
        return original(target, *args, **kwargs)

    with patch.object(Path, "unlink", fail_one):
        result = logs.run("run", exit_code=1)
    assert "warning:" in result.stderr
    assert str(path) in result.stderr
    assert "injected failure" in result.stderr
    assert "TASK-1 left at todo" in result.stderr
    assert path.exists()


def test_continuation(logs: RunLogRepo):
    """A continued agent session writes to the same log as the first, so one file holds the whole
    attempt.
    """
    ticket = logs.fixture(
        "continued = '-c' in sys.argv\n"
        "label = 'second' if continued else 'first'\n"
        "print(label + '-out', flush=True)\n"
        "print(label + '-err', file=sys.stderr, flush=True)\n"
        "if continued:\n"
        "    path = next(Path('chitty/tasks').glob('TASK-1--*.md'))\n"
        "    path.write_text(path.read_text().replace('status: doing', 'status: review'))\n"
        "    subprocess.run(['git', 'commit', '-qm', 'review', str(path)], check=True)\n"
    )["id"]
    result = logs.run("run", "--ticket", ticket)
    assert result.stdout == f"{ticket}: doing → review\n"
    assert logs.one_log(result).splitlines() == [
        f"chitty run session 1: agent {Path(sys.executable).resolve()}, model agent default",
        "first-out",
        "first-err",
        f"chitty run session 2: agent {Path(sys.executable).resolve()}, model agent default",
        "second-out",
        "second-err",
    ]


def test_timeout(logs: RunLogRepo):
    """A timed-out agent's error note names its log, which holds the agent's output."""
    ticket = logs.fixture("print('timeout-marker', flush=True)\ntime.sleep(60)\n", timeout=2)["id"]
    with agent_timeout_after(lambda log: log_contains(log, b"timeout-marker")):
        result = logs.run("run", "--ticket", ticket)
    assert result.stdout == f"{ticket}: doing → error\n"
    assert "timed out" in logs.json("show", ticket)["notes"]
    logs.assert_error_log(ticket, result, "timeout-marker")


def test_setup_failure(logs: RunLogRepo):
    """A setup failure's error note names the run log, so the person can find its output."""
    ticket = logs.fixture("print('unexpected')\n", setup="false")["id"]
    result = logs.run("run", "--ticket", ticket)
    assert result.stdout == f"{ticket}: todo → error\n"
    assert "setup" in logs.json("show", ticket)["notes"]
    logs.assert_error_log(ticket, result, "")


def test_nonzero_exit_after_commit_error_note_names_log(logs: RunLogRepo):
    """An agent that commits then exits non-zero gets an error note naming its log."""
    ticket = logs.fixture(
        "Path('work.txt').write_text('work')\n"
        "subprocess.run(['git', 'add', 'work.txt'], check=True)\n"
        "subprocess.run(['git', 'commit', '-qm', 'work'], check=True)\n"
        "print('nonzero-marker', flush=True)\n"
        "sys.exit(1)\n"
    )["id"]
    result = logs.run("run", "--ticket", ticket)
    logs.assert_error_log(ticket, result, "nonzero-marker")


def test_stalled_agent_error_note_names_log(logs: RunLogRepo):
    """An agent that stops without moving its ticket gets an error note naming its log."""
    ticket = logs.fixture(
        "import subprocess\n"
        "subprocess.run(['git', 'commit', '--allow-empty', '-qm', 'agent'], check=True)\n"
        "print('stalled-marker', flush=True)\n"
    )["id"]
    result = logs.run("run", "--ticket", ticket)
    logs.assert_error_log(ticket, result, "stalled-marker")


def test_collision(logs: RunLogRepo):
    """A run whose log file already exists stops before changing anything and leaves that file
    untouched, so no earlier log is overwritten.
    """
    logs.check_creation_failure(collision=True)


def test_blocked_parent(logs: RunLogRepo):
    """A run whose log folder cannot be created stops before changing anything, so a failed run
    leaves no branch, worktree or commit behind.
    """
    logs.check_creation_failure(collision=False)
