import json
import os
import stat
import subprocess
import sys
from pathlib import Path
from unittest.mock import patch

import pytest

from tests.conftest import CliRepo


class RunErrorReporterRepo(CliRepo):
    def git(self, *args: str) -> None:
        subprocess.run(["git", *args], cwd=self.root, check=True, capture_output=True)

    def setup_repo(self, reporter: str | None) -> None:
        config = self.root / "chitty.toml"
        text = (
            config.read_text()
            .replace("autocommit = false", 'autocommit = true\nsetup = "true"')
            .replace(
                'agent_command = "pi --chitty-{mode} {id}"', 'agent_command = "false {mode} {id}"'
            )
        )
        if reporter is not None:
            text = text.replace(
                "autocommit = true", f"autocommit = true\nerror_reporter = {reporter!r}"
            )
        config.write_text(text)
        self.git("init", "--quiet")
        self.git("branch", "-M", "main")
        self.git("config", "user.email", "test@example.com")
        self.git("config", "user.name", "Test")
        self.git("add", "--all")
        self.git("commit", "--quiet", "-m", "setup")

    def write_reporter(self, *, exit_code: int = 0) -> tuple[str, Path]:
        record = self.tmp / "report.json"
        script = self.tmp / "bin" / "report"
        script.parent.mkdir(exist_ok=True)
        script.write_text(
            "#!" + sys.executable + "\n"
            "import json, sys\n"
            f"open({str(record)!r}, 'w').write(json.dumps(sys.argv[1:]))\n"
            f"sys.exit({exit_code})\n"
        )
        script.chmod(script.stat().st_mode | stat.S_IXUSR)
        return f"{script} {{message}} {{context}}", record

    def add_ticket(self) -> None:
        self.run("add", "Work", "-d", "A task")

    def run_failing_agent(self):
        bindir = self.tmp / "agentbin"
        bindir.mkdir(exist_ok=True)
        agent = bindir / "false"
        agent.write_text(
            "#!" + sys.executable + "\nimport subprocess, sys\n"
            "subprocess.run(['git', 'commit', '--allow-empty', '--quiet', '-m', 'agent'], "
            "check=True)\n"
            "sys.exit(7)\n"
        )
        agent.chmod(agent.stat().st_mode | stat.S_IXUSR)
        env = os.environ.copy()
        env["PATH"] = f"{bindir}:{env['PATH']}"
        with patch.dict(os.environ, env):
            return self.run("run", "--mode", "work")


@pytest.fixture
def reporting(cli: CliRepo) -> RunErrorReporterRepo:
    case = RunErrorReporterRepo(cli.tmp, cli.root, cli.config_home)
    return case


def test_crash_reports_and_reraises(reporting: RunErrorReporterRepo):
    """An unexpected crash calls `error_reporter` with the traceback and still re-raises, so the
    crash is both recorded and visible.
    """
    reporter, record = reporting.write_reporter()
    reporting.setup_repo(reporter)
    with (
        patch("chitty.run._preflight", side_effect=RuntimeError("boom")),
        pytest.raises(RuntimeError, match="boom"),
    ):
        reporting.run("run", "--mode", "work")
    message, context = json.loads(record.read_text())
    assert message == "RuntimeError: boom"
    assert "boom" in json.loads(context)["traceback"]


def test_keyboard_interrupt_outside_phases_does_not_report(
    reporting: RunErrorReporterRepo,
):
    """A Ctrl-C between phases exits 130 without calling `error_reporter`, since a person stopping
    the run is not an error.
    """
    reporter, record = reporting.write_reporter()
    reporting.setup_repo(reporter)
    with patch("chitty.run._preflight", side_effect=KeyboardInterrupt):
        reporting.run("run", "--mode", "work", exit_code=130)
    assert not record.exists()


def test_failing_ticket_run_becomes_error_and_reports(reporting: RunErrorReporterRepo):
    """A failing agent session moves the ticket to `error` and calls `error_reporter`."""
    reporter, record = reporting.write_reporter()
    reporting.setup_repo(reporter)
    reporting.add_ticket()
    reporting.run_failing_agent()
    assert record.exists()
    assert reporting.json("show", "TASK-1")["status"] == "error"


def test_setup_failure_output_goes_to_the_log(reporting: RunErrorReporterRepo):
    """Setup output goes to `.chitty/check.log` and the note points there, so long output never
    floods the ticket.
    """
    reporting.setup_repo(None)
    config = reporting.root / "chitty.toml"
    config.write_text(
        config.read_text().replace(
            'setup = "true"',
            "setup = \"sh -c 'echo SETUP_MARKER; echo SETUP_ERR >&2; exit 9'\"",
        )
    )
    reporting.git("add", "chitty.toml")
    reporting.git("commit", "--quiet", "-m", "configure failing setup")
    reporting.add_ticket()
    reporting.run("edit", "TASK-1", "-s", "doing")
    reporting.git("branch", "task-1")
    reporting.run("run", "--mode", "work")

    main_ticket = subprocess.run(
        ["git", "show", "main:chitty/tasks/TASK-1--work.md"],
        cwd=reporting.root,
        capture_output=True,
        text=True,
        check=True,
    ).stdout
    assert "status: doing" in main_ticket
    note = reporting.json("show", "TASK-1")["notes"]
    assert "setup exited with status 9; output in `.chitty/check.log`" in note
    assert "SETUP_MARKER" not in note
    log = (reporting.root / ".worktrees/task-1/.chitty/check.log").read_text()
    assert log.startswith("# chitty setup: ")
    assert "SETUP_MARKER" in log
    assert "SETUP_ERR" in log
    assert log.endswith("# exit 9\n")


def test_recoverable_ticket_failure_calls_reporter(reporting: RunErrorReporterRepo):
    """A ticket moved to `error` is reported with its ID, phase, log path and log tail, and a
    failing reporter only warns.
    """
    reporter, record = reporting.write_reporter(exit_code=7)
    reporting.setup_repo(reporter)
    reporting.add_ticket()
    result = reporting.run_failing_agent()
    assert "warning: error_reporter exited with status 7" in result.stderr
    message, raw_context = json.loads(record.read_text())
    context = json.loads(raw_context)
    assert message.startswith("TASK-1 moved to error (agent):")
    assert context["ticket"] == "TASK-1"
    assert context["phase"] == "agent"
    log = Path(context["log"])
    assert log.is_file()
    assert log.is_relative_to(reporting.root / ".git/chitty/run")
    assert isinstance(context["log_tail"], str)
    assert reporting.json("show", "TASK-1")["status"] == "error"


def test_setup_failure_reports_check_log_tail(reporting: RunErrorReporterRepo):
    """A setup failure's report carries the tail of the setup log, so the cause is visible without
    opening the worktree.
    """
    reporter, record = reporting.write_reporter()
    reporting.setup_repo(reporter)
    config = reporting.root / "chitty.toml"
    config.write_text(
        config.read_text().replace(
            'setup = "true"', "setup = \"sh -c 'echo SETUP_MARKER; exit 9'\""
        )
    )
    reporting.git("add", "chitty.toml")
    reporting.git("commit", "--quiet", "-m", "configure failing setup")
    reporting.add_ticket()
    reporting.run("edit", "TASK-1", "-s", "doing")
    reporting.git("branch", "task-1")
    reporting.run("run", "--mode", "work")
    message, raw_context = json.loads(record.read_text())
    assert message.startswith("TASK-1 moved to error (setup):")
    assert "SETUP_MARKER" in json.loads(raw_context)["log_tail"]


def test_agent_start_failure_calls_reporter(reporting: RunErrorReporterRepo):
    """An agent that fails before committing anything is reported exactly once."""
    reporter, record = reporting.write_reporter()
    script = reporting.tmp / "bin" / "report"
    count = reporting.tmp / "calls"
    script.write_text(
        script.read_text().replace(
            "import json, sys\n", f"import json, sys\nopen({str(count)!r}, 'a').write('x')\n"
        )
    )
    reporting.setup_repo(reporter)
    reporting.add_ticket()
    reporting.run("run", "--mode", "work", exit_code=1)
    message, _ = json.loads(record.read_text())
    assert "agent failed before committing anything" in message
    assert count.read_text() == "x"


def test_interrupted_agent_calls_reporter(reporting: RunErrorReporterRepo):
    """An agent killed by SIGINT is reported with its phase and output tail; the run exits 130."""
    reporter, record = reporting.write_reporter()
    reporting.setup_repo(reporter)
    agent = reporting.tmp / "interrupt-agent"
    agent.write_text(
        "#!" + sys.executable + " -S\nimport os, signal\n"
        "print('INTERRUPT_MARKER', flush=True)\nos.kill(os.getpid(), signal.SIGINT)\n"
    )
    agent.chmod(agent.stat().st_mode | stat.S_IXUSR)
    config = reporting.root / "chitty.toml"
    config.write_text(
        config.read_text().replace(
            'agent_command = "false {mode} {id}"',
            f'agent_command = "{agent} {{mode}} {{id}}"',
        )
    )
    reporting.git("add", "chitty.toml")
    reporting.git("commit", "--quiet", "-m", "configure interrupting agent")
    reporting.add_ticket()

    result = reporting.run("run", "--mode", "work", exit_code=130)

    assert "interrupted during agent" in result.stderr
    message, context = json.loads(record.read_text())
    assert message == "interrupted during agent"
    assert json.loads(context)["phase"] == "agent"
    assert "INTERRUPT_MARKER" in json.loads(context)["log_tail"]


def test_argument_error_reports_message_and_ticket_context(
    reporting: RunErrorReporterRepo,
):
    """A bad `chitty run` argument is reported with the actor, so misconfigured runners show up in
    the error log.
    """
    reporter, record = reporting.write_reporter()
    reporting.setup_repo(reporter)
    reporting.add_ticket()
    result = reporting.run("run", "--ticket", "TASK-1", "--mode", "work", exit_code=1)
    assert "--mode cannot be used with --ticket" in result.stderr
    message, context = json.loads(record.read_text())
    assert message == "--mode cannot be used with --ticket"
    assert "actor" in json.loads(context)


def test_reporter_failure_preserves_argument_error(
    reporting: RunErrorReporterRepo, subtests: pytest.Subtests
):
    """A missing or failing `error_reporter` only warns, and the original error is still shown."""
    reporter, _ = reporting.write_reporter(exit_code=7)
    missing = str(reporting.tmp / "missing-reporter")
    reporting.setup_repo(missing)
    config = reporting.root / "chitty.toml"
    original_config = config.read_text()
    for command, warning in (
        (missing, "warning: error_reporter did not run:"),
        (reporter, "warning: error_reporter exited with status 7"),
    ):
        with subtests.test(command=command):
            config.write_text(original_config.replace(repr(missing), repr(command)))
            result = reporting.run("run", "--ticket", "TASK-1", "--mode", "work", exit_code=1)
            assert warning in result.stderr
            assert "--mode cannot be used with --ticket" in result.stderr


def test_main_checkout_discovery_error_reports(reporting: RunErrorReporterRepo):
    """Failing to find the main checkout is reported, since a runner in a broken repository must not
    fail silently.
    """
    reporter, record = reporting.write_reporter()
    reporting.setup_repo(reporter)
    reporting.add_ticket()
    (reporting.root / ".git").rename(reporting.root / "git-metadata")
    result = reporting.run("run", "--ticket", "TASK-1", exit_code=1)
    assert "git rev-parse --git-common-dir" in result.stderr
    message, context = json.loads(record.read_text())
    assert "git rev-parse --git-common-dir" in message
    assert json.loads(context)["actor"]


def test_empty_queue_does_not_report_without_agent_identity(
    reporting: RunErrorReporterRepo,
):
    """An empty queue is not an error, so nothing is reported, even with no agent identity set."""
    reporter, record = reporting.write_reporter()
    reporting.setup_repo(reporter)
    with patch.dict(
        os.environ,
        {
            "CHITTY_ACTOR": "",
            "CLAUDE_CODE_SESSION_ID": "",
            "CHITTY_PI_SESSION_ID": "",
            "PI_SESSION_ID": "",
            "CODEX_THREAD_ID": "",
            "CODEX_SESSION_ID": "",
            "ANTIGRAVITY_CONVERSATION_ID": "",
        },
    ):
        reporting.run("run", "--mode", "work", exit_code=3)
    assert not record.exists()
