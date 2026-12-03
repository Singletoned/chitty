import os
import shutil
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

import pytest


def git(cwd, *args):
    return subprocess.run(["git", "-C", str(cwd), *args], check=True, capture_output=True)


@dataclass
class Trial:
    root: Path
    repo: Path
    bin: Path
    git_log: Path
    trial_root: Path
    trial: Path

    def write(self, path, content):
        target = self.repo / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content)

    def landed(self):
        git(self.repo, "add", "-A")
        git(self.repo, "commit", "-m", "implementation", "-m", "Task: TASK-10146")
        git(self.trial, "fetch", "origin")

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


@pytest.fixture
def trial(tmp_path: Path) -> Trial:
    root = tmp_path
    repo = root / "reference"
    repo.mkdir()
    git(repo, "init", "-b", "main")
    git(repo, "config", "user.email", "test@example.com")
    git(repo, "config", "user.name", "Test")
    scripts = repo / "scripts/worker_trial"
    scripts.mkdir(parents=True)
    source = Path(__file__).resolve().parents[1] / "scripts/worker_trial"
    for path in source.glob("hidden_tests*"):
        shutil.copy(path, scripts / path.name)
    bin_dir = root / "bin"
    trial_root = root / "trial"
    result = Trial(
        root=root,
        repo=repo,
        bin=bin_dir,
        git_log=root / "git.log",
        trial_root=trial_root,
        trial=trial_root / "runs/v--task-10146",
    )
    result.write("src/example.py", 'VALUE = "reference"\n')
    result.write("tests/__init__.py", "")
    result.write("tests/fixture\nx.txt", "reference only")
    git(repo, "add", ".")
    git(repo, "commit", "-m", "base")
    bin_dir.mkdir()
    wrapper = bin_dir / "git"
    wrapper.write_text(
        f'#!/bin/sh\nprintf "%s\\n" "$*" >> "$GIT_LOG"\nexec "{shutil.which("git")}" "$@"\n'
    )
    wrapper.chmod(0o755)
    result.trial.parent.mkdir(parents=True)
    subprocess.run(["git", "clone", "-q", str(repo), str(result.trial)], check=True)
    git(result.trial, "config", "user.email", "test@example.com")
    git(result.trial, "config", "user.name", "Test")
    git(result.trial, "checkout", "-b", "task-10146")
    (result.trial / ".venv/bin").mkdir(parents=True)
    (result.trial / ".venv/bin/python").symlink_to(sys.executable)
    (result.trial / "src/example.py").write_text('VALUE = "trial"\n')
    git(result.trial, "add", "src/example.py")
    git(result.trial, "commit", "-m", "trial")
    return result


def test_landed_test_path_with_space(trial: Trial):
    trial.write("tests/fixture\n[x].txt", "landed fixture")
    trial.write(
        "tests/test_with space.py",
        "import unittest\nfrom pathlib import Path\nimport example\n"
        # The generated sample runs under unittest, not pytest.
        "class TestTrial(unittest.Test"
        "Case):\n"
        "    def test_trial(self):\n"
        '        self.assertEqual(example.VALUE, "trial")\n'
        '        fixture = Path("tests/fixture\\n[x].txt")\n'
        '        self.assertEqual(fixture.read_text(), "landed fixture")\n'
        '        self.assertFalse(Path("tests/fixture\\nx.txt").exists())\n',
    )
    # The glob-matching file is tracked only in the reference tree.
    git(trial.trial, "rm", "tests/fixture\nx.txt")
    git(trial.trial, "commit", "-m", "remove reference fixture")
    trial.landed()
    result = trial.invoke()
    assert result.returncode == 0, result.stderr
    assert "Ran 1 test" in result.stdout
    assert "OK" in result.stdout
    assert "Ran 1 test" in Path(str(trial.trial) + ".hidden.out").read_text()


def test_no_landed_tests_is_an_error(trial: Trial, subtests):
    for deletion in (False, True):
        with subtests.test(deletion=deletion):
            if deletion:
                trial.write("tests/test_removed.py", "")
                git(trial.repo, "add", ".")
                git(trial.repo, "commit", "-m", "add test")
                (trial.repo / "tests/test_removed.py").unlink()
            else:
                trial.write("src/example.py", 'VALUE = "changed"\n')
            trial.landed()
            trial.git_log.unlink(missing_ok=True)
            result = trial.invoke()
            assert result.returncode != 0
            assert "no" in result.stderr.lower()
            assert "Ran " not in result.stdout + result.stderr
            assert "worktree add" not in trial.git_log.read_text()
