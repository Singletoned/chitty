import json
import os
import stat
import subprocess
import sys
from pathlib import Path
from unittest.mock import patch

from tests.test_cli import CliTestCase


class TestRunErrorReporter(CliTestCase):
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
        self.run_cli("add", "Work", "-d", "A task")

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
            return self.run_cli("run", "--mode", "work")

    def test_crash_reports_and_reraises(self):
        reporter, record = self.write_reporter()
        self.setup_repo(reporter)
        with (
            patch("chitty.run._preflight", side_effect=RuntimeError("boom")),
            self.assertRaisesRegex(RuntimeError, "boom"),
        ):
            self.run_cli("run", "--mode", "work")
        message, context = json.loads(record.read_text())
        self.assertEqual(message, "RuntimeError: boom")
        self.assertIn("boom", json.loads(context)["traceback"])

    def test_keyboard_interrupt_outside_phases_does_not_report(self):
        reporter, record = self.write_reporter()
        self.setup_repo(reporter)
        with patch("chitty.run._preflight", side_effect=KeyboardInterrupt):
            self.run_cli("run", "--mode", "work", exit_code=130)
        self.assertFalse(record.exists())

    def test_failing_ticket_run_becomes_error_and_reports(self):
        reporter, record = self.write_reporter()
        self.setup_repo(reporter)
        self.add_ticket()
        self.run_failing_agent()
        self.assertTrue(record.exists())
        self.assertEqual(self.json("show", "TASK-1")["status"], "error")

    def test_setup_failure_output_goes_to_the_log(self):
        self.setup_repo(None)
        config = self.root / "chitty.toml"
        config.write_text(
            config.read_text().replace(
                'setup = "true"',
                "setup = \"sh -c 'echo SETUP_MARKER; echo SETUP_ERR >&2; exit 9'\"",
            )
        )
        self.git("add", "chitty.toml")
        self.git("commit", "--quiet", "-m", "configure failing setup")
        self.add_ticket()
        self.run_cli("edit", "TASK-1", "-s", "doing")
        self.git("branch", "task-1")
        self.run_cli("run", "--mode", "work")

        main_ticket = subprocess.run(
            ["git", "show", "main:chitty/tasks/TASK-1--work.md"],
            cwd=self.root,
            capture_output=True,
            text=True,
            check=True,
        ).stdout
        self.assertIn("status: doing", main_ticket)
        note = self.json("show", "TASK-1")["notes"]
        self.assertIn("setup exited with status 9; output in `.chitty/check.log`", note)
        self.assertNotIn("SETUP_MARKER", note)
        log = (self.root / ".worktrees/task-1/.chitty/check.log").read_text()
        self.assertTrue(log.startswith("# chitty setup: "))
        self.assertIn("SETUP_MARKER", log)
        self.assertIn("SETUP_ERR", log)
        self.assertTrue(log.endswith("# exit 9\n"))

    def test_recoverable_ticket_failure_calls_reporter(self):
        reporter, record = self.write_reporter(exit_code=7)
        self.setup_repo(reporter)
        self.add_ticket()
        result = self.run_failing_agent()
        self.assertIn("warning: error_reporter exited with status 7", result.stderr)
        message, raw_context = json.loads(record.read_text())
        context = json.loads(raw_context)
        self.assertTrue(message.startswith("TASK-1 moved to error (agent):"))
        self.assertEqual(context["ticket"], "TASK-1")
        self.assertEqual(context["phase"], "agent")
        log = Path(context["log"])
        self.assertTrue(log.is_file())
        self.assertTrue(log.is_relative_to(self.root / ".git/chitty/run"))
        self.assertIsInstance(context["log_tail"], str)
        self.assertEqual(self.json("show", "TASK-1")["status"], "error")

    def test_setup_failure_reports_check_log_tail(self):
        reporter, record = self.write_reporter()
        self.setup_repo(reporter)
        config = self.root / "chitty.toml"
        config.write_text(
            config.read_text().replace(
                'setup = "true"', "setup = \"sh -c 'echo SETUP_MARKER; exit 9'\""
            )
        )
        self.git("add", "chitty.toml")
        self.git("commit", "--quiet", "-m", "configure failing setup")
        self.add_ticket()
        self.run_cli("edit", "TASK-1", "-s", "doing")
        self.git("branch", "task-1")
        self.run_cli("run", "--mode", "work")
        message, raw_context = json.loads(record.read_text())
        self.assertTrue(message.startswith("TASK-1 moved to error (setup):"))
        self.assertIn("SETUP_MARKER", json.loads(raw_context)["log_tail"])

    def test_agent_start_failure_calls_reporter(self):
        reporter, record = self.write_reporter()
        script = self.tmp / "bin" / "report"
        count = self.tmp / "calls"
        script.write_text(
            script.read_text().replace(
                "import json, sys\n", f"import json, sys\nopen({str(count)!r}, 'a').write('x')\n"
            )
        )
        self.setup_repo(reporter)
        self.add_ticket()
        self.run_cli("run", "--mode", "work", exit_code=1)
        message, _ = json.loads(record.read_text())
        self.assertIn("agent failed before committing anything", message)
        self.assertEqual(count.read_text(), "x")

    def test_interrupted_agent_calls_reporter(self):
        reporter, record = self.write_reporter()
        self.setup_repo(reporter)
        agent = self.tmp / "interrupt-agent"
        agent.write_text(
            "#!" + sys.executable + " -S\nimport os, signal\n"
            "print('INTERRUPT_MARKER', flush=True)\nos.kill(os.getpid(), signal.SIGINT)\n"
        )
        agent.chmod(agent.stat().st_mode | stat.S_IXUSR)
        config = self.root / "chitty.toml"
        config.write_text(
            config.read_text().replace(
                'agent_command = "false {mode} {id}"',
                f'agent_command = "{agent} {{mode}} {{id}}"',
            )
        )
        self.git("add", "chitty.toml")
        self.git("commit", "--quiet", "-m", "configure interrupting agent")
        self.add_ticket()

        result = self.run_cli("run", "--mode", "work", exit_code=130)

        self.assertIn("interrupted during agent", result.stderr)
        message, context = json.loads(record.read_text())
        self.assertEqual(message, "interrupted during agent")
        self.assertEqual(json.loads(context)["phase"], "agent")
        self.assertIn("INTERRUPT_MARKER", json.loads(context)["log_tail"])

    def test_argument_error_reports_message_and_ticket_context(self):
        reporter, record = self.write_reporter()
        self.setup_repo(reporter)
        self.add_ticket()
        result = self.run_cli("run", "--ticket", "TASK-1", "--mode", "work", exit_code=1)
        self.assertIn("--mode cannot be used with --ticket", result.stderr)
        message, context = json.loads(record.read_text())
        self.assertEqual(message, "--mode cannot be used with --ticket")
        self.assertIn("actor", json.loads(context))

    def test_reporter_failure_preserves_argument_error(self):
        reporter, _ = self.write_reporter(exit_code=7)
        missing = str(self.tmp / "missing-reporter")
        self.setup_repo(missing)
        config = self.root / "chitty.toml"
        original_config = config.read_text()
        for command, warning in (
            (missing, "warning: error_reporter did not run:"),
            (reporter, "warning: error_reporter exited with status 7"),
        ):
            with self.subTest(command=command):
                config.write_text(original_config.replace(repr(missing), repr(command)))
                result = self.run_cli("run", "--ticket", "TASK-1", "--mode", "work", exit_code=1)
                self.assertIn(warning, result.stderr)
                self.assertIn("--mode cannot be used with --ticket", result.stderr)

    def test_main_checkout_discovery_error_reports(self):
        reporter, record = self.write_reporter()
        self.setup_repo(reporter)
        self.add_ticket()
        (self.root / ".git").rename(self.root / "git-metadata")
        result = self.run_cli("run", "--ticket", "TASK-1", exit_code=1)
        self.assertIn("git rev-parse --git-common-dir", result.stderr)
        message, context = json.loads(record.read_text())
        self.assertIn("git rev-parse --git-common-dir", message)
        self.assertTrue(json.loads(context)["actor"])

    def test_empty_queue_does_not_report_without_agent_identity(self):
        reporter, record = self.write_reporter()
        self.setup_repo(reporter)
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
            self.run_cli("run", "--mode", "work", exit_code=3)
        self.assertFalse(record.exists())
