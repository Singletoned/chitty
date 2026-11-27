import json
import os
import shlex
import subprocess
import sys
from pathlib import Path

from tests.test_cli import CliTestCase


class TestColdReadCommand(CliTestCase):
    def setUp(self):
        super().setUp()
        self.run_cli("add", "Fixture", "-d", "Fixture description", "-s", "cold-read")
        self.script = self.tmp / "reader.py"
        self.record = self.tmp / "record.json"
        self.script.write_text(
            "import json, os, shutil, sys\n"
            f"open({str(self.record)!r}, 'w').write(json.dumps("
            "[sys.argv[1:], os.path.realpath(shutil.which('chitty'))]))\n"
            "print('FINDINGS')\n"
        )

    def configure(self, command):
        config = self.root / "chitty.toml"
        text = config.read_text()
        config.write_text(
            text.replace(
                'workflow = "runner"',
                f'workflow = "runner"\ncold_read_command = {json.dumps(command)}',
            )
        )

    def invoke(self, *args):
        return subprocess.run(
            [str(Path(sys.executable).parent / "chitty"), *args],
            cwd=self.root,
            capture_output=True,
            text=True,
            check=False,
        )

    def command(self):
        return f"{shlex.quote(sys.executable)} {shlex.quote(str(self.script))}"

    def test_runs_reader_with_prompt_and_checkout_executable_without_writes(self):
        self.configure(self.command() + " {id} {prompt}")
        expected = self.invoke("guide", "cold-read", "TASK-1")
        self.assertEqual(expected.returncode, 0, expected.stderr)
        before = {p: p.read_bytes() for p in (self.root / "chitty").rglob("*") if p.is_file()}
        result = self.invoke("cold-read", "TASK-1", "the fixture")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("FINDINGS", result.stdout)
        args, executable = json.loads(self.record.read_text())
        self.assertEqual(args, ["TASK-1", expected.stdout + "\n\nThe planner doubts: the fixture"])
        self.assertEqual(executable, os.path.realpath(Path(sys.executable).parent / "chitty"))
        self.assertEqual(
            before, {p: p.read_bytes() for p in (self.root / "chitty").rglob("*") if p.is_file()}
        )

    def test_invalid_commands(self):
        original = (self.root / "chitty.toml").read_text()
        for command in (None, self.command(), "'unbalanced {prompt}"):
            with self.subTest(command=command):
                (self.root / "chitty.toml").write_text(original)
                if command is not None:
                    self.configure(command)
                result = self.invoke("cold-read", "TASK-1")
                self.assertEqual(result.returncode, 1, result.stderr)
                self.assertIn("cold_read_command", result.stderr)
                self.assertNotIn("Traceback", result.stderr)
                self.assertFalse(self.record.exists())

    def test_status_refusal_and_exit_code(self):
        self.configure(self.command() + " {prompt}")
        self.run_cli("edit", "TASK-1", "-s", "planning")
        self.run_cli("edit", "TASK-1", "-s", "todo")
        result = self.invoke("cold-read", "TASK-1")
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertIn("is todo in this checkout, not cold-read", result.stderr)
        self.assertFalse(self.record.exists())
        self.run_cli("edit", "TASK-1", "-s", "planning")
        self.run_cli("edit", "TASK-1", "-s", "cold-read")
        self.script.write_text("raise SystemExit(3)\n")
        self.assertEqual(self.invoke("cold-read", "TASK-1").returncode, 3)
