"""`scripts/release.sh` releases from a temporary worktree.

Each test builds a repository with a bare `origin`, the real release scripts,
a fixture `Makefile`, a stub `watch_release.py` and fake `uv` and `sump` on
`PATH`, so the release runs end to end without the network.
"""

import os
import shutil
import stat
import subprocess
import tempfile
import unittest
from pathlib import Path

CHECKOUT = Path(__file__).parents[1]

MAKEFILE = """\
install:
\ttrue

check:
\tsh "$(CHECK_SCRIPT)"

test:
\ttrue
"""

WATCH = """\
import os, sys
from pathlib import Path
Path(os.environ["WATCHED"]).write_text(sys.argv[1])
"""

# `uv run python ARGS` becomes `python3 ARGS`, with this checkout's `src`
# importable so `scripts/release_version.py` can read the tickets.
FAKE_UV = """\
#!/bin/sh
shift
shift
exec python3 "$@"
"""


class TestReleaseScript(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.tmp = Path(directory.name).resolve()
        self.origin = self.tmp / "origin.git"
        self.root = self.tmp / "repo"
        self.watched = self.tmp / "watched"
        self.check_script = self.tmp / "check.sh"
        self.check_script.write_text("true\n")
        self.linux_script = self.tmp / "linux.sh"
        self.linux_script.write_text("true\n")
        subprocess.run(
            ["git", "init", "--quiet", "--bare", "-b", "main", str(self.origin)], check=True
        )
        self.root.mkdir()
        self.git("init", "--quiet", "-b", "main")
        self.git("config", "user.email", "test@example.com")
        self.git("config", "user.name", "Test")
        (self.root / "Makefile").write_text(MAKEFILE)
        (self.root / "scripts").mkdir()
        for name in ("release.sh", "release_version.py", "report_release_failure.py"):
            shutil.copy(CHECKOUT / "scripts" / name, self.root / "scripts" / name)
        (self.root / "scripts" / "check_linux.sh").write_text(
            f'git log -1 --format=%s >> "{self.tmp}/linux-ran"\nsh "{self.linux_script}"\n'
        )
        (self.root / "scripts" / "watch_release.py").write_text(WATCH)
        (self.root / "src" / "chitty").mkdir(parents=True)
        (self.root / "src" / "chitty" / "__init__.py").write_text('__version__ = "0.1.0"\n')
        (self.root / "chitty" / "tasks").mkdir(parents=True)
        (self.root / "chitty" / "tasks" / ".gitkeep").write_text("")
        (self.root / "notes.txt").write_text("committed\n")
        (self.root / ".gitignore").write_text(".worktrees/\n")
        self.git("add", "--all")
        self.git("commit", "--quiet", "-m", "base")
        self.git("tag", "v0.1.0")
        self.git("remote", "add", "origin", str(self.origin))
        self.git("push", "--quiet", "origin", "main", "v0.1.0")
        bin_dir = self.tmp / "bin"
        bin_dir.mkdir()
        uv = bin_dir / "uv"
        uv.write_text(FAKE_UV)
        uv.chmod(uv.stat().st_mode | stat.S_IXUSR)
        self.sump_calls = self.tmp / "sump-calls"
        sump = bin_dir / "sump"
        sump.write_text(f'#!/bin/sh\nprintf "%s\\n" "$*" >> "{self.sump_calls}"\n')
        sump.chmod(sump.stat().st_mode | stat.S_IXUSR)
        self.env = {
            **os.environ,
            "PATH": f"{bin_dir}:{os.environ['PATH']}",
            "PYTHONPATH": str(CHECKOUT / "src"),
            "CHECK_SCRIPT": str(self.check_script),
            "WATCHED": str(self.watched),
            "XDG_DATA_HOME": str(self.tmp / "data"),
        }
        self.env.pop("VIRTUAL_ENV", None)
        self.env.pop("UV_PROJECT_ENVIRONMENT", None)

    def git(self, *args: str, cwd: Path | None = None) -> str:
        return subprocess.run(
            ["git", *args], cwd=cwd or self.root, check=True, capture_output=True, text=True
        ).stdout

    def release(self) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            ["sh", "scripts/release.sh"],
            cwd=self.root,
            env=self.env,
            capture_output=True,
            text=True,
            check=False,
        )

    def origin_git(self, *args: str) -> str:
        return subprocess.run(
            ["git", "--git-dir", str(self.origin), *args],
            check=True,
            capture_output=True,
            text=True,
        ).stdout

    def test_releases_while_main_moves_and_the_checkout_is_dirty(self):
        # The check commits to the main checkout, as a runner landing a ticket would.
        self.check_script.write_text(
            f'echo moved > "{self.root}/moved.txt"\n'
            f'git -C "{self.root}" add moved.txt\n'
            f'git -C "{self.root}" commit --quiet -m "landed during release"\n'
        )
        (self.root / "notes.txt").write_text("uncommitted edit\n")
        (self.root / "untracked.txt").write_text("untracked\n")

        result = self.release()

        assert result.returncode == 0, result.stderr
        assert not self.sump_calls.exists()
        assert self.origin_git("log", "-1", "--format=%s", "main").strip() == "Release 0.1.1"
        assert self.origin_git("rev-parse", "v0.1.1^{commit}") == self.origin_git(
            "rev-parse", "main"
        )
        assert '__version__ = "0.1.1"' in (self.root / "src/chitty/__init__.py").read_text()
        local = self.git("log", "--format=%s", "main").splitlines()
        assert "Release 0.1.1" in local
        assert "landed during release" in local
        assert (self.root / "notes.txt").read_text() == "uncommitted edit\n"
        assert (self.root / "untracked.txt").exists()
        assert not (self.root / ".worktrees" / "release").exists()
        assert self.watched.read_text() == "0.1.1"
        assert (self.tmp / "linux-ran").read_text() == "Release 0.1.1\n"
        pending = self.tmp / "data" / "chitty" / "pending-release"
        assert pending.read_text().strip() == "0.1.1"

    def test_failed_linux_check_pushes_nothing_and_removes_the_worktree(self):
        self.linux_script.write_text("exit 1\n")
        main_before = self.git("rev-parse", "main")
        origin_before = self.origin_git("rev-parse", "main")

        result = self.release()

        assert result.returncode != 0
        assert "Linux check failed at 0.1.1" in result.stderr
        assert self.origin_git("rev-parse", "main") == origin_before
        assert self.git("rev-parse", "main") == main_before
        assert self.git("tag", "--list", "v0.1.1") == ""
        assert self.origin_git("tag", "--list", "v0.1.1") == ""
        assert not (self.root / ".worktrees" / "release").exists()
        assert not self.watched.exists()

    def test_failed_check_publishes_nothing_and_removes_the_worktree(self):
        self.check_script.write_text("exit 1\n")
        main_before = self.git("rev-parse", "main")
        origin_before = self.origin_git("rev-parse", "main")

        result = self.release()

        assert result.returncode != 0
        assert "checks failed at 0.1.1" in result.stderr
        assert self.git("rev-parse", "main") == main_before
        assert self.origin_git("rev-parse", "main") == origin_before
        assert self.git("tag", "--list", "v0.1.1") == ""
        assert not (self.root / ".worktrees" / "release").exists()
        assert not self.watched.exists()
        assert not (self.tmp / "linux-ran").exists()

    def test_failure_writes_a_log_and_captures_it_in_sump_once(self):
        self.check_script.write_text("echo check output line\nexit 1\n")

        result = self.release()

        assert result.returncode != 0
        (log,) = (self.root / "tmp" / "release").glob("*.log")
        assert f"full log: {log}" in result.stderr
        assert "check output line" in log.read_text()
        assert "checks failed at 0.1.1" in log.read_text()
        (call,) = self.sump_calls.read_text().splitlines()
        assert "capture chitty --message make release failed: release: checks failed" in call
        assert str(log) in call

    def test_main_behind_origin_is_refused(self):
        other = self.tmp / "other"
        subprocess.run(["git", "clone", "--quiet", str(self.origin), str(other)], check=True)
        self.git("config", "user.email", "test@example.com", cwd=other)
        self.git("config", "user.name", "Test", cwd=other)
        (other / "elsewhere.txt").write_text("pushed elsewhere\n")
        self.git("add", "elsewhere.txt", cwd=other)
        self.git("commit", "--quiet", "-m", "elsewhere", cwd=other)
        self.git("push", "--quiet", "origin", "main", cwd=other)

        result = self.release()

        assert result.returncode != 0
        assert "main is behind origin/main" in result.stderr
        assert not (self.root / ".worktrees" / "release").exists()


if __name__ == "__main__":
    unittest.main()
