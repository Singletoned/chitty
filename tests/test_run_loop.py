import io
import os
import re
import signal
import stat
import subprocess
import sys
import time
from contextlib import redirect_stderr
from datetime import datetime, timedelta
from pathlib import Path
from unittest.mock import Mock, patch

import pytest
from hypothesis import HealthCheck, given, settings
from hypothesis import strategies as st

from chitty import commands
from chitty.actor import _SESSION_IDENTITIES
from chitty.errors import NO_NEXT_TICKET_EXIT
from chitty.run import RUN_LOOP_PAUSE_SECONDS, LoopSignals, run_loop
from chitty.store import Repo
from tests.conftest import CliRepo, RunnerRepo


class RunLoopRepo(CliRepo):
    def git(self, *args: str) -> None:
        subprocess.run(["git", *args], cwd=self.root, check=True, capture_output=True)

    def setup_run(self) -> None:
        config = self.root / "chitty.toml"
        config.write_text(
            config.read_text().replace("autocommit = false", 'autocommit = true\nsetup = "true"')
        )
        self.git("init", "--quiet")
        self.git("branch", "-M", "main")
        self.git("config", "user.email", "test@example.com")
        self.git("config", "user.name", "Test")
        self.git("add", "--all")
        self.git("commit", "--quiet", "-m", "setup")


@pytest.fixture
def loop_repo(cli: CliRepo) -> RunLoopRepo:
    case = RunLoopRepo(cli.tmp, cli.root, cli.config_home)
    return case


@settings(suppress_health_check=[HealthCheck.function_scoped_fixture])
@given(st.lists(st.sampled_from([0, NO_NEXT_TICKET_EXIT]), max_size=20))
def test_idle_command_runs_once_per_idle_streak(loop_repo: RunLoopRepo, codes: list[int]):
    config = loop_repo.root / "chitty.toml"
    text = config.read_text()
    if 'idle_command = "notify {message}"' not in text:
        config.write_text(
            text.replace(
                "autocommit = false", 'autocommit = false\nidle_command = "notify {message}"'
            )
        )
    repo = Repo.open(loop_repo.root)
    summary = loop_repo.root / ".git/chitty/idle-summary.txt"
    summary.parent.mkdir(parents=True, exist_ok=True)
    attempts = iter([*codes, 2])
    notifications = []
    expected = []
    idle = False
    for index, code in enumerate(codes):
        if code == NO_NEXT_TICKET_EXIT and not idle:
            expected.append(f"summary {index}")
        idle = code == NO_NEXT_TICKET_EXIT
    index = 0

    def run(argv, **kwargs):
        nonlocal index
        if argv[0] == "notify":
            notifications.append(argv[1])
            return subprocess.CompletedProcess(argv, 0)
        code = next(attempts)
        if code == NO_NEXT_TICKET_EXIT:
            summary.write_text(f"summary {index}")
        index += 1
        return subprocess.CompletedProcess(argv, code)

    with (
        patch("chitty.run.Path.is_file", return_value=True),
        patch("chitty.run.git_common_dir", return_value=loop_repo.root / ".git"),
        patch("chitty.run.LoopSignals.attempt", side_effect=run),
        patch("chitty.run.subprocess.run", side_effect=run),
        patch("chitty.run.time.sleep"),
    ):
        assert run_loop(repo, (), forever=True) == 2
    assert notifications == expected


def test_failing_idle_command_warns_and_continues(loop_repo: RunLoopRepo, capsys):
    config = loop_repo.root / "chitty.toml"
    text = config.read_text()
    if 'idle_command = "notify {message}"' not in text:
        config.write_text(
            text.replace(
                "autocommit = false", 'autocommit = false\nidle_command = "notify {message}"'
            )
        )
    repo = Repo.open(loop_repo.root)
    summary = loop_repo.root / ".git/chitty/idle-summary.txt"
    summary.parent.mkdir(parents=True, exist_ok=True)
    summary.write_text("empty")
    codes = iter([NO_NEXT_TICKET_EXIT, 0, 2])

    def run(argv, **kwargs):
        return subprocess.CompletedProcess(argv, 7 if argv[0] == "notify" else next(codes))

    with (
        patch("chitty.run.Path.is_file", return_value=True),
        patch("chitty.run.git_common_dir", return_value=loop_repo.root / ".git"),
        patch("chitty.run.LoopSignals.attempt", side_effect=run),
        patch("chitty.run.subprocess.run", side_effect=run),
        patch("chitty.run.time.sleep"),
    ):
        assert run_loop(repo, (), forever=True) == 2
    assert "warning: idle_command exited with status 7" in capsys.readouterr().err


def test_missing_idle_summary_fails_loudly(loop_repo: RunLoopRepo):
    config = loop_repo.root / "chitty.toml"
    config.write_text(
        config.read_text().replace(
            "autocommit = false", 'autocommit = false\nidle_command = "notify {message}"'
        )
    )
    repo = Repo.open(loop_repo.root)
    with (
        patch("chitty.run.Path.is_file", return_value=True),
        patch("chitty.run.git_common_dir", return_value=loop_repo.root / ".git"),
        patch(
            "chitty.run.LoopSignals.attempt",
            return_value=subprocess.CompletedProcess([], NO_NEXT_TICKET_EXIT),
        ),
        pytest.raises(FileNotFoundError, match="idle-summary.txt"),
    ):
        run_loop(repo, ())


def test_stop_reports_once(loop_repo: RunLoopRepo):
    """`chitty run --loop` keeps going through success and idle exits but stops on any other exit
    and reports it once, with enough context to diagnose.
    """
    repo = Repo.open(loop_repo.root)
    with (
        patch("chitty.run.report_error") as report,
        patch("chitty.run.Path.is_file", return_value=True),
        patch(
            "chitty.run.LoopSignals.attempt",
            side_effect=[
                subprocess.CompletedProcess([], 0),
                subprocess.CompletedProcess([], NO_NEXT_TICKET_EXIT),
                subprocess.CompletedProcess([], 2),
            ],
        ),
        patch("chitty.run.time.sleep"),
    ):
        assert run_loop(repo, ("--mode", "work"), forever=True) == 2
    report.assert_called_once()
    actual_repo, message, context = report.call_args.args
    assert actual_repo is repo
    assert message == "chitty run --loop stopped: exit 2"
    assert context["phase"] == "loop"
    assert context["exit_code"] == 2
    assert context["arguments"] == ["--mode", "work"]
    assert context["actor"]


def test_stop_reports_without_actor_environment(loop_repo: RunLoopRepo, monkeypatch):
    repo = Repo.open(loop_repo.root)
    monkeypatch.delenv("CHITTY_ACTOR", raising=False)
    for variable, _ in _SESSION_IDENTITIES:
        monkeypatch.delenv(variable, raising=False)
    with (
        patch("chitty.run.report_error") as report,
        patch("chitty.run.Path.is_file", return_value=True),
        patch("chitty.run.LoopSignals.attempt", return_value=subprocess.CompletedProcess([], 2)),
    ):
        assert run_loop(repo, ()) == 2
    report.assert_called_once()
    assert isinstance(report.call_args.args[2]["actor"], str)
    assert report.call_args.args[2]["actor"]


def test_loop_marks_attempts_and_outcomes_on_stderr(loop_repo: RunLoopRepo):
    """The loop prints a ruled line for each attempt and its outcome on stderr, so a person can scan
    a long run.
    """
    repo = Repo.open(loop_repo.root)
    output = io.StringIO()
    children = [
        subprocess.CompletedProcess([], 0),
        subprocess.CompletedProcess([], 2),
    ]
    with (
        patch("chitty.run.Path.is_file", return_value=True),
        patch("chitty.run.LoopSignals.attempt", side_effect=children) as run,
        patch("chitty.run.time.sleep"),
        patch("chitty.run.shutil.get_terminal_size", return_value=os.terminal_size((80, 24))),
        redirect_stderr(output),
    ):
        assert run_loop(repo, ()) == 2
    assert run.call_count == 2
    lines = output.getvalue().splitlines()
    assert len(lines) == 4, lines
    assert re.search(r"^━━━━ chitty run · \d{2}:\d{2}:\d{2} ━+$", lines[0])
    assert re.search(r"^━━━━ finished · next run at \d{2}:\d{2}:\d{2} ━+$", lines[1])
    assert re.search(r"^━━━━ chitty run · \d{2}:\d{2}:\d{2} ━+$", lines[2])
    assert re.search(r"^━━━━ stopped · exit 2 ━+$", lines[3])


def test_loop_marks_idle_queue_and_schedules_from_attempt_end(loop_repo: RunLoopRepo):
    """An idle attempt says there was no ticket and times the next run from the end of the attempt,
    so the stated time is the real one.
    """
    repo = Repo.open(loop_repo.root)
    output = io.StringIO()
    attempt_end = datetime(2026, 1, 1, 12, 0, 0)
    with (
        patch("chitty.run.Path.is_file", return_value=True),
        patch(
            "chitty.run.LoopSignals.attempt",
            side_effect=[
                subprocess.CompletedProcess([], NO_NEXT_TICKET_EXIT),
                subprocess.CompletedProcess([], 2),
            ],
        ),
        patch("chitty.run.time.sleep") as sleep,
        patch("chitty.run.datetime") as clock,
        patch("chitty.run.shutil.get_terminal_size", return_value=os.terminal_size((80, 24))),
        redirect_stderr(output),
    ):
        clock.now.side_effect = [
            datetime(2026, 1, 1, 11, 59, 0),
            attempt_end,
            attempt_end,
        ]
        clock.side_effect = datetime
        assert run_loop(repo, (), forever=True) == 2
    next_run = attempt_end + timedelta(seconds=RUN_LOOP_PAUSE_SECONDS)
    assert f"no ticket · next run at {next_run:%H:%M:%S}" in output.getvalue()
    sleep.assert_called_once_with(RUN_LOOP_PAUSE_SECONDS)


def test_loop_runs_agent_then_waits_for_idle_work(loop_repo: RunLoopRepo):
    """The loop runs a ticket, then waits and tries again, and passes arguments after `--` on to the
    agent.
    """
    loop_repo.setup_run()
    loop_repo.run("add", "-s", "todo", "Work", "-d", "A task")
    fake = loop_repo.root / "bin" / "pi"
    fake.parent.mkdir()
    fake.write_text(
        "#!" + sys.executable + "\n"
        "from pathlib import Path\n"
        "import subprocess, sys\n"
        "Path('agent-args').write_text(repr(sys.argv[1:]))\n"
        "subprocess.run(['git', 'add', 'agent-args'], check=True)\n"
        "subprocess.run(['git', 'commit', '-m', 'work\\n\\nTask: TASK-1'], check=True)\n"
        "subprocess.run(['chitty', 'edit', 'TASK-1', '-s', 'review'], check=True)\n"
    )
    fake.chmod(fake.stat().st_mode | stat.S_IXUSR)
    with (
        patch.dict(os.environ, {"PATH": f"{fake.parent}:{os.environ.get('PATH', '')}"}),
        patch("chitty.run.time.sleep", side_effect=[None, KeyboardInterrupt]) as sleep,
        patch("chitty.run.report_error") as report,
    ):
        result = loop_repo.run(
            "run",
            "--forever",
            "--mode",
            "work",
            "--",
            "--model",
            "gpt-6-luna",
            exit_code=130,
        )
    assert result.exit_code == 130
    task = Repo.open(loop_repo.root).find(Repo.open(loop_repo.root).resolve("TASK-1"))
    assert task.task.frontmatter.status == "review"
    assert sleep.call_count == 2
    report.assert_not_called()
    assert (
        "'--model', 'gpt-6-luna'" in (loop_repo.root / ".worktrees/task-1/agent-args").read_text()
    )


def test_loop_rejects_ticket_and_stops_on_errors(loop_repo: RunLoopRepo):
    """`--loop` refuses `--ticket`, and stops at once on a config error instead of retrying a run
    that can never succeed.
    """
    assert (
        "--loop cannot be used with --ticket"
        in loop_repo.run("run", "--loop", "--ticket", "TASK-1", exit_code=2).output
    )
    loop_repo.setup_run()
    config = loop_repo.root / "chitty.toml"
    config.write_text(config.read_text().replace("autocommit = true", "autocommit = false"))
    with patch("chitty.run.time.sleep") as sleep:
        result = loop_repo.run("run", "--loop", exit_code=1)
    assert result.exit_code == 1
    sleep.assert_not_called()


@pytest.mark.parametrize("forever", [False, True])
def test_loop_stops_when_idle(loop_repo: RunLoopRepo, forever: bool):
    config = loop_repo.root / "chitty.toml"
    config.write_text(
        config.read_text().replace(
            "autocommit = false", 'autocommit = false\nidle_command = "notify {message}"'
        )
    )
    repo = Repo.open(loop_repo.root)
    summary = loop_repo.root / ".git/chitty/idle-summary.txt"
    summary.parent.mkdir(parents=True, exist_ok=True)
    summary.write_text("empty")
    codes = iter([0, 0, NO_NEXT_TICKET_EXIT, 2])
    attempts = []
    notifications = []

    def run(argv, **kwargs):
        if argv[0] == "notify":
            notifications.append(argv[1])
            return subprocess.CompletedProcess(argv, 0)
        attempts.append(argv)
        return subprocess.CompletedProcess(argv, next(codes))

    with (
        patch("chitty.run.Path.is_file", return_value=True),
        patch("chitty.run.git_common_dir", return_value=loop_repo.root / ".git"),
        patch("chitty.run.LoopSignals.attempt", side_effect=run),
        patch("chitty.run.subprocess.run", side_effect=run),
        patch("chitty.run.time.sleep") as sleep,
        patch("chitty.run.report_error") as report,
    ):
        assert run_loop(repo, (), forever=forever) == (2 if forever else 0)
    assert len(attempts) == (4 if forever else 3)
    assert notifications == ["empty"]
    assert sleep.call_count == (3 if forever else 2)
    assert report.call_count == (1 if forever else 0)


@pytest.mark.parametrize(
    "options, expected",
    [
        (("--forever",), True),
        (("--loop", "--forever"), True),
        (("--loop",), False),
    ],
)
def test_loop_cli_modes(loop_repo: RunLoopRepo, options: tuple[str, ...], expected: bool):
    with patch("chitty.cli.run_loop", return_value=0) as loop:
        loop_repo.run("run", *options)
    assert loop.call_args.kwargs["forever"] is expected


def test_forever_rejects_ticket(loop_repo: RunLoopRepo):
    with patch("chitty.cli.run_loop") as loop:
        loop_repo.run("run", "--forever", "--ticket", "1", exit_code=2)
    loop.assert_not_called()


def test_loop_signal_handlers_restore_and_defer_during_spawn():
    original = signal.getsignal(signal.SIGTERM)
    process = Mock()
    process.wait.return_value = 0
    with LoopSignals() as signals:
        assert signal.getsignal(signal.SIGTERM) == signals.handle

        def spawn(argv):
            signals.handle(signal.SIGTERM, None)
            return process

        with (
            patch("chitty.run.subprocess.Popen", side_effect=spawn),
            pytest.raises(KeyboardInterrupt),
        ):
            signals.attempt(["attempt"])
        process.terminate.assert_called_once()
    assert signal.getsignal(signal.SIGTERM) == original


def test_loop_attempt_finishes_without_interruption():
    with LoopSignals() as signals, patch("chitty.run.subprocess.Popen") as popen:
        popen.return_value.wait.return_value = 7
        assert signals.attempt(["attempt"]).returncode == 7


def wait_for_file(path, proc):
    deadline = time.monotonic() + 30
    while not path.exists() and time.monotonic() < deadline:
        assert proc.poll() is None, proc.communicate()[1].decode()
        time.sleep(0.02)
    assert path.exists()


def exercise_signal(runner: RunnerRepo, sig, *, group=False, second=False):
    runner.ticket()
    ready = runner.tmp / "ready"
    terminated = runner.tmp / "terminated"
    agent = runner.bindir / "fake-agent"
    agent.write_text(
        f"#!{sys.executable}\n"
        "import os, signal, time\n"
        "signal.signal(signal.SIGINT, signal.SIG_IGN)\n"
        + (
            f"signal.signal(signal.SIGTERM, lambda *_: open({str(terminated)!r}, 'w').close())\n"
            if second
            else ""
        )
        + f"open({str(ready)!r} + '.tmp', 'w').write(f'{{os.getppid()}} {{os.getpid()}}')\n"
        f"os.replace({str(ready)!r} + '.tmp', {str(ready)!r})\n"
        "time.sleep(60)\n"
    )
    agent.chmod(0o755)
    proc = subprocess.Popen(
        [str(Path(sys.executable).parent / "chitty"), "run", "--loop", "--mode", "work"],
        cwd=runner.root,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.PIPE,
        start_new_session=True,
    )
    pids = []
    try:
        wait_for_file(ready, proc)
        pids = [int(pid) for pid in ready.read_text().split()]
        assert len(pids) == 2
        if group:
            os.killpg(proc.pid, sig)
        else:
            os.kill(proc.pid, sig)
        if second:
            wait_for_file(terminated, proc)
            os.kill(proc.pid, signal.SIGTERM)
        _, stderr = proc.communicate(timeout=15)
        assert proc.returncode == 130, stderr
        assert not commands.running_processes(pids)
    finally:
        if proc.poll() is None:
            proc.kill()
            proc.wait()
        for pid in pids:
            commands.signal_process(pid, signal.SIGKILL)


@pytest.mark.parametrize("sig", [signal.SIGINT, signal.SIGTERM, signal.SIGHUP])
def test_signal_stops_attempt_and_agent(runner: RunnerRepo, sig):
    exercise_signal(runner, sig)


def test_ctrl_c_stops_attempt_and_agent(runner: RunnerRepo):
    exercise_signal(runner, signal.SIGINT, group=True)


def test_second_signal_still_stops_agent(runner: RunnerRepo):
    exercise_signal(runner, signal.SIGTERM, second=True)


def wait_for_pause(log, proc):
    deadline = time.monotonic() + 30
    while time.monotonic() < deadline:
        assert proc.poll() is None
        if log.exists() and "next run at" in log.read_text():
            return
        time.sleep(0.02)
    pytest.fail("loop did not enter its pause")


@pytest.mark.parametrize("sig", [signal.SIGINT, signal.SIGTERM, signal.SIGHUP])
def test_signal_during_pause_stops_loop(loop_repo: RunLoopRepo, sig):
    loop_repo.setup_run()
    log = loop_repo.tmp / "loop.log"
    with log.open("w") as output:
        proc = subprocess.Popen(
            [str(Path(sys.executable).parent / "chitty"), "run", "--forever"],
            cwd=loop_repo.root,
            stdout=subprocess.DEVNULL,
            stderr=output,
            start_new_session=True,
        )
        try:
            wait_for_pause(log, proc)
            os.kill(proc.pid, sig)
            assert proc.wait(timeout=10) == 130
            assert log.read_text().count("chitty run ·") == 1
        finally:
            if proc.poll() is None:
                proc.kill()
                proc.wait()


def test_ignored_hangup_stays_ignored(loop_repo: RunLoopRepo):
    loop_repo.setup_run()
    log = loop_repo.tmp / "loop.log"
    with log.open("w") as output:
        proc = subprocess.Popen(
            [
                sys.executable,
                "-c",
                (
                    "import os, signal, sys; signal.signal(signal.SIGHUP, signal.SIG_IGN); "
                    "os.execv(sys.argv[1], sys.argv[1:])"
                ),
                str(Path(sys.executable).parent / "chitty"),
                "run",
                "--forever",
            ],
            cwd=loop_repo.root,
            stdout=subprocess.DEVNULL,
            stderr=output,
            start_new_session=True,
        )
        try:
            wait_for_pause(log, proc)
            os.kill(proc.pid, signal.SIGHUP)
            time.sleep(0.2)
            assert proc.poll() is None
            os.kill(proc.pid, signal.SIGTERM)
            assert proc.wait(timeout=10) == 130
        finally:
            if proc.poll() is None:
                proc.kill()
                proc.wait()
