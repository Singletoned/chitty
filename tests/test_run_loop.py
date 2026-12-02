import io
import os
import re
import stat
import subprocess
import sys
from contextlib import redirect_stderr
from datetime import datetime, timedelta
from unittest.mock import patch

from chitty.errors import NO_NEXT_TICKET_EXIT
from chitty.run import RUN_LOOP_PAUSE_SECONDS, run_loop
from chitty.store import Repo
from tests.test_cli import CliTestCase


class TestRunLoop(CliTestCase):
    def test_stop_reports_once(self):
        repo = Repo.open(self.root)
        with (
            patch("chitty.run.report_error") as report,
            patch("chitty.run.Path.is_file", return_value=True),
            patch(
                "chitty.run.subprocess.run",
                side_effect=[
                    subprocess.CompletedProcess([], 0),
                    subprocess.CompletedProcess([], NO_NEXT_TICKET_EXIT),
                    subprocess.CompletedProcess([], 2),
                ],
            ),
            patch("chitty.run.time.sleep"),
        ):
            assert run_loop(repo, ("--mode", "work")) == 2
        report.assert_called_once()
        actual_repo, message, context = report.call_args.args
        assert actual_repo is repo
        assert message == "chitty run --loop stopped: exit 2"
        assert context["phase"] == "loop"
        assert context["exit_code"] == 2
        assert context["arguments"] == ["--mode", "work"]
        assert context["actor"]

    def test_loop_marks_attempts_and_outcomes_on_stderr(self):
        repo = Repo.open(self.root)
        output = io.StringIO()
        children = [
            subprocess.CompletedProcess([], 0),
            subprocess.CompletedProcess([], 2),
        ]
        with (
            patch("chitty.run.Path.is_file", return_value=True),
            patch("chitty.run.subprocess.run", side_effect=children) as run,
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

    def test_loop_marks_idle_queue_and_schedules_from_attempt_end(self):
        repo = Repo.open(self.root)
        output = io.StringIO()
        attempt_end = datetime(2026, 1, 1, 12, 0, 0)
        with (
            patch("chitty.run.Path.is_file", return_value=True),
            patch(
                "chitty.run.subprocess.run",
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
            assert run_loop(repo, ()) == 2
        next_run = attempt_end + timedelta(seconds=RUN_LOOP_PAUSE_SECONDS)
        assert f"no ticket · next run at {next_run:%H:%M:%S}" in output.getvalue()
        sleep.assert_called_once_with(RUN_LOOP_PAUSE_SECONDS)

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

    def test_help_explains_loop(self):
        help_text = self.run_cli("run", "--help").output
        assert "--loop" in help_text
        assert "60 seconds" in help_text

    def test_loop_runs_agent_then_waits_for_idle_work(self):
        self.setup_run()
        self.run_cli("add", "Work", "-d", "A task")
        fake = self.root / "bin" / "pi"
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
            result = self.run_cli(
                "run",
                "--loop",
                "--mode",
                "work",
                "--",
                "--model",
                "gpt-6-luna",
                exit_code=130,
            )
        assert result.exit_code == 130
        task = Repo.open(self.root).find(Repo.open(self.root).resolve("TASK-1"))
        assert task.task.frontmatter.status == "review"
        assert sleep.call_count == 2
        report.assert_not_called()
        assert "'--model', 'gpt-6-luna'" in (self.root / ".worktrees/task-1/agent-args").read_text()

    def test_loop_rejects_ticket_and_stops_on_errors(self):
        assert (
            "--loop cannot be used with --ticket"
            in self.run_cli("run", "--loop", "--ticket", "TASK-1", exit_code=2).output
        )
        self.setup_run()
        config = self.root / "chitty.toml"
        config.write_text(config.read_text().replace("autocommit = true", "autocommit = false"))
        with patch("chitty.run.time.sleep") as sleep:
            result = self.run_cli("run", "--loop", exit_code=1)
        assert result.exit_code == 1
        sleep.assert_not_called()
