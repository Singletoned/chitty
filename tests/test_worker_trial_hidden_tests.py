import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


class TestHiddenTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.repo = self.root / "reference"
        self.repo.mkdir()
        self.git(self.repo, "init", "-b", "main")
        self.git(self.repo, "config", "user.email", "test@example.com")
        self.git(self.repo, "config", "user.name", "Test")
        scripts = self.repo / "scripts/worker_trial"
        scripts.mkdir(parents=True)
        source = Path(__file__).resolve().parents[1] / "scripts/worker_trial"
        for path in source.glob("hidden_tests*"):
            shutil.copy(path, scripts / path.name)
        self.write("src/example.py", 'VALUE = "reference"\n')
        self.write("tests/__init__.py", "")
        self.write("tests/fixture\nx.txt", "reference only")
        self.git(self.repo, "add", ".")
        self.git(self.repo, "commit", "-m", "base")
        self.bin = self.root / "bin"
        self.bin.mkdir()
        self.git_log = self.root / "git.log"
        wrapper = self.bin / "git"
        wrapper.write_text(
            f'#!/bin/sh\nprintf "%s\\n" "$*" >> "$GIT_LOG"\nexec "{shutil.which("git")}" "$@"\n'
        )
        wrapper.chmod(0o755)
        self.trial_root = self.root / "trial"
        self.trial = self.trial_root / "runs/v--task-10146"
        self.trial.parent.mkdir(parents=True)
        subprocess.run(["git", "clone", "-q", str(self.repo), str(self.trial)], check=True)
        self.git(self.trial, "checkout", "-b", "task-10146")
        (self.trial / ".venv/bin").mkdir(parents=True)
        (self.trial / ".venv/bin/python").symlink_to(sys.executable)
        (self.trial / "src/example.py").write_text('VALUE = "trial"\n')
        self.git(self.trial, "add", "src/example.py")
        self.git(self.trial, "commit", "-m", "trial")

    def git(self, cwd, *args):
        return subprocess.run(["git", "-C", str(cwd), *args], check=True, capture_output=True)

    def write(self, path, content):
        target = self.repo / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content)

    def landed(self):
        self.git(self.repo, "add", "-A")
        self.git(self.repo, "commit", "-m", "implementation", "-m", "Task: TASK-10146")
        self.git(self.trial, "fetch", "origin")

    def invoke(self):
        return subprocess.run(
            ["sh", str(self.repo / "scripts/worker_trial/hidden_tests.sh"), "v", "TASK-10146"],
            env={
                **os.environ,
                "TRIAL_DIR": str(self.trial_root),
                "PATH": f"{self.bin}{os.pathsep}{os.environ['PATH']}",
                "GIT_LOG": str(self.git_log),
            },
            text=True,
            capture_output=True,
            check=False,
        )

    def test_landed_test_path_with_space(self):
        self.write("tests/fixture\n[x].txt", "landed fixture")
        self.write(
            "tests/test_with space.py",
            "import unittest\nfrom pathlib import Path\nimport example\n"
            "class TestTrial(unittest.TestCase):\n"
            "    def test_trial(self):\n"
            '        self.assertEqual(example.VALUE, "trial")\n'
            '        fixture = Path("tests/fixture\\n[x].txt")\n'
            '        self.assertEqual(fixture.read_text(), "landed fixture")\n'
            '        self.assertFalse(Path("tests/fixture\\nx.txt").exists())\n',
        )
        # The glob-matching file is tracked only in the reference tree.
        self.git(self.trial, "rm", "tests/fixture\nx.txt")
        self.git(self.trial, "commit", "-m", "remove reference fixture")
        self.landed()
        result = self.invoke()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("Ran 1 test", result.stdout)
        self.assertIn("OK", result.stdout)
        self.assertIn("Ran 1 test", Path(str(self.trial) + ".hidden.out").read_text())

    def test_no_landed_tests_is_an_error(self):
        for deletion in (False, True):
            with self.subTest(deletion=deletion):
                if deletion:
                    self.write("tests/test_removed.py", "")
                    self.git(self.repo, "add", ".")
                    self.git(self.repo, "commit", "-m", "add test")
                    (self.repo / "tests/test_removed.py").unlink()
                else:
                    self.write("src/example.py", 'VALUE = "changed"\n')
                self.landed()
                self.git_log.unlink(missing_ok=True)
                result = self.invoke()
                self.assertNotEqual(result.returncode, 0)
                self.assertIn("no", result.stderr.lower())
                self.assertNotIn("Ran ", result.stdout + result.stderr)
                self.assertNotIn("worktree add", self.git_log.read_text())
