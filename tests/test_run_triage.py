import json
import stat
import subprocess
import sys
from pathlib import Path

from chitty.errors import ChittyError
from chitty.locks import triage_lock
from chitty.store import Repo, guide
from tests.test_cli import CliTestCase


class TestRunTriage(CliTestCase):
    def script(self, name, body):
        path = self.tmp / name
        path.write_text(f"#!{sys.executable}\n" + body)
        path.chmod(path.stat().st_mode | stat.S_IXUSR)
        return path

    def setup_runner(self, output="errors", source_exit=0, agent_exit=0):
        self.calls = self.tmp / "calls"
        self.source_calls = self.tmp / "source-calls"
        self.report = self.tmp / "report"
        source = self.script(
            "source",
            "from pathlib import Path\nimport sys\n"
            f"Path({str(self.source_calls)!r}).write_text('called')\n"
            f"print({output!r})\nsys.exit({source_exit})\n",
        )
        executable = Path(sys.executable).parent / "chitty"
        agent = self.script(
            "agent",
            f"""import json, os, subprocess, sys
from pathlib import Path
with open({str(self.calls)!r}, 'a') as f:
    f.write(json.dumps([os.getcwd(), sys.argv[1:]]) + '\\n')
if sys.argv[1] == 'triage':
    if {agent_exit}:
        sys.exit({agent_exit})
    subprocess.run([{str(executable)!r}, 'add', 'Found bug', '-d', 'Error',
                    '-l', 'bug'], check=True)
else:
    subprocess.run([{str(executable)!r}, 'edit', 'TASK-1', '-s', 'blocked',
                    '--note', 'Test obstacle'], check=True)
""",
        )
        reporter = self.script(
            "reporter",
            "import sys\nfrom pathlib import Path\n"
            f"Path({str(self.report)!r}).write_text(sys.argv[1])\n",
        )
        config = self.root / "chitty.toml"
        text = config.read_text().replace(
            "autocommit = false",
            f"autocommit = true\nsetup = 'true'\nerror_source = '{source}'\n"
            f"triage_model = 'test/model'\nerror_reporter = '{reporter} {{context}}'",
        )
        text = text.replace(
            'agent_command = "pi --chitty-{mode} {id}"',
            f'agent_command = "{agent} {{mode}} {{prompt}}"',
        )
        config.write_text(text)
        for args in (
            ("init", "--quiet"),
            ("branch", "-M", "main"),
            ("config", "user.email", "test@example.com"),
            ("config", "user.name", "Test"),
            ("add", "--all"),
            ("commit", "--quiet", "-m", "setup"),
        ):
            subprocess.run(["git", *args], cwd=self.root, check=True, capture_output=True)

    def calls_read(self):
        return [json.loads(line) for line in self.calls.read_text().splitlines()]

    def test_source_output_starts_one_triage_session_before_selection(self):
        self.setup_runner(output="  an error  ")
        self.run_cli("run", "--mode", "work")
        calls = self.calls_read()
        self.assertEqual([call[1][0] for call in calls], ["triage", "work"])
        self.assertEqual(calls[0][0], str(self.root))
        prompt = calls[0][1][1]
        repo = Repo.open(self.root)
        self.assertTrue(
            prompt.startswith(
                guide("triage", None, directory=self.root, workflow=repo.config.workflow)
            )
        )
        self.assertTrue(prompt.endswith("an error"))
        self.assertEqual(calls[0][1][2:], ["--model", "test/model"])
        self.assertIn("bug", self.json("show", "TASK-1")["labels"])

    def test_failing_source_or_triage_session_stops_the_run(self):
        for source_exit, agent_exit, setting, status in (
            (3, 0, "error_source", 3),
            (0, 4, "agent_command", 4),
        ):
            with self.subTest(setting=setting):
                # Each subtest needs a fresh repository.
                if (self.root / ".git").exists():
                    import shutil

                    shutil.rmtree(self.root / ".git")
                self.setup_runner(source_exit=source_exit, agent_exit=agent_exit)
                result = self.run_cli("run", exit_code=1)
                self.assertIn(f"{setting} exited with status {status}", result.stderr)
                self.assertEqual(json.loads(self.report.read_text())["phase"], "triage")
                self.assertFalse((self.root / ".worktrees/task-1").exists())

    def test_blank_source_output_starts_no_triage_session(self):
        self.setup_runner(output="  ")
        self.run_cli("add", "Work", "-d", "A task")
        self.run_cli("run")
        self.assertEqual([call[1][0] for call in self.calls_read()], ["work"])

    def test_triage_skipped_when_lock_held_or_ticket_named(self):
        self.setup_runner()
        self.run_cli("add", "Work", "-d", "A task")
        with triage_lock(self.root) as acquired:
            self.assertTrue(acquired)
            self.run_cli("run")
        self.assertFalse(self.source_calls.exists())
        self.run_cli("edit", "TASK-1", "-s", "todo")
        self.run_cli("run", "--ticket", "TASK-1")
        self.assertFalse(self.source_calls.exists())
        self.assertEqual([call[1][0] for call in self.calls_read()], ["work", "work"])

    def test_blank_triage_settings_are_rejected(self):
        config = self.root / "chitty.toml"
        original = config.read_text()
        for setting in ("error_source", "triage_model"):
            with self.subTest(setting=setting):
                config.write_text(
                    original.replace("autocommit = false", f'autocommit = false\n{setting} = "  "')
                )
                with self.assertRaisesRegex(ChittyError, setting):
                    Repo.open(self.root)

    def test_preflight_refuses_source_without_prompt_command(self):
        config = self.root / "chitty.toml"
        config.write_text(
            config.read_text().replace(
                "autocommit = false", 'autocommit = true\nsetup = "true"\nerror_source = "errors"'
            )
        )
        for args in (
            ("init", "--quiet"),
            ("branch", "-M", "main"),
            ("config", "user.email", "test@example.com"),
            ("config", "user.name", "Test"),
            ("add", "--all"),
            ("commit", "--quiet", "-m", "setup"),
        ):
            subprocess.run(["git", *args], cwd=self.root, check=True)
        result = self.run_cli("run", exit_code=1)
        self.assertIn("error_source", result.stderr)
        self.assertIn("{prompt}", result.stderr)
        self.assertFalse((self.root / ".worktrees").exists())

    def test_preflight_uses_selected_agent(self):
        from chitty.run import _preflight

        config = self.root / "chitty.toml"
        config.write_text(
            config.read_text().replace(
                "autocommit = false",
                'autocommit = true\nsetup = "true"\nerror_source = "errors"',
            )
            + '\n[agent_commands]\ngood = "pi -p {prompt}"\nbad = "pi {id}"\n'
        )
        subprocess.run(["git", "init", "--quiet"], cwd=self.root, check=True)
        repo = Repo.open(self.root)
        _preflight(repo, "good")
        with self.assertRaisesRegex(ChittyError, r"error_source.*\{prompt\}"):
            _preflight(repo, "bad")
