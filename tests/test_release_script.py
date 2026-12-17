"""`scripts/release.sh` releases from a temporary worktree.

Each test builds a repository with a bare `origin`, the real release scripts,
a fixture `Makefile`, a stub `watch_release.py` and fake `uv` and `sump` on
`PATH`, so the release runs end to end without the network.
"""

import json
import os
import shlex
import shutil
import stat
import subprocess
import sys
from pathlib import Path

import pytest

from tests.support import CONFIG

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
# importable so `chitty_dev.release_version` can read the tickets.
FAKE_UV = """\
#!/bin/sh
printf '%s\n%s\n' "${VIRTUAL_ENV-unset}" "${UV_PROJECT_ENVIRONMENT-unset}" > "$UV_ENV_RECORD"
shift
shift
exec python3 "$@"
"""


class ReleaseRepo:
    def __init__(self, tmp_path: Path):
        self.tmp = tmp_path.resolve()
        self.origin = self.tmp / "origin.git"
        self.root = self.tmp / "repo"
        self.watched = self.tmp / "watched"
        self.setup_script = self.tmp / "setup.sh"
        self.setup_script.write_text("true\n")
        self.uv_env_record = self.tmp / "uv-env"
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
        setup = json.dumps(f"sh {shlex.quote(str(self.setup_script))}")
        (self.root / "chitty.toml").write_text(
            CONFIG.replace('check = "true"', f'setup = {setup}\ncheck = "true"')
        )
        (self.root / "scripts").mkdir()
        for name in ("release.sh", "report_release_failure.py"):
            shutil.copy(CHECKOUT / "scripts" / name, self.root / "scripts" / name)
        (self.root / "scripts" / "check_linux.sh").write_text(
            f'git log -1 --format=%s >> "{self.tmp}/linux-ran"\nsh "{self.linux_script}"\n'
        )
        (self.root / "scripts" / "watch_release.py").write_text(WATCH)
        checked = str(self.tmp / "public-checked")
        (self.root / "scripts" / "public_check.py").write_text(
            f"import sys\nfrom pathlib import Path\nPath({checked!r}).write_text(sys.argv[1])\n"
        )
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
        chitty = bin_dir / "chitty"
        chitty.write_text(f"#!{sys.executable}\nfrom chitty.cli import main\nmain()\n")
        chitty.chmod(chitty.stat().st_mode | stat.S_IXUSR)
        self.sump_calls = self.tmp / "sump-calls"
        sump = bin_dir / "sump"
        sump.write_text(f'#!/bin/sh\nprintf "%s\\n" "$*" >> "{self.sump_calls}"\n')
        sump.chmod(sump.stat().st_mode | stat.S_IXUSR)
        self.env = {
            **os.environ,
            "PATH": f"{bin_dir}:{os.environ['PATH']}",
            "PYTHONPATH": str(CHECKOUT / "src"),
            "CHECK_SCRIPT": str(self.check_script),
            "UV_ENV_RECORD": str(self.uv_env_record),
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


@pytest.fixture
def release_repo(tmp_path: Path) -> ReleaseRepo:
    return ReleaseRepo(tmp_path)


def test_chitty_sets_up_the_release_worktree(release_repo: ReleaseRepo):
    worktree = release_repo.root / ".worktrees/detached-release"
    record = release_repo.tmp / "setup-record"
    release_repo.setup_script.write_text(
        f'{{ pwd; git rev-parse HEAD; git symbolic-ref -q HEAD || echo detached; }} >> "{record}"\n'
    )
    (release_repo.root / "Makefile").write_text(MAKEFILE.replace("\ttrue", "\tfalse", 1))
    release_repo.git("add", "Makefile")
    release_repo.git("commit", "--quiet", "-m", "fail install")
    main = release_repo.git("rev-parse", "main").strip()
    release_repo.env["VIRTUAL_ENV"] = str(release_repo.tmp / "outside-venv")
    release_repo.env["UV_PROJECT_ENVIRONMENT"] = str(release_repo.tmp / "outside-uv")

    result = release_repo.release()

    assert result.returncode == 0, result.stderr
    assert record.read_text().splitlines() == [str(worktree), main, "detached"]
    assert release_repo.uv_env_record.read_text().splitlines() == ["unset", str(worktree / ".venv")]
    assert not worktree.exists()


def test_failed_setup_is_logged_and_removes_the_worktree(release_repo: ReleaseRepo):
    release_repo.setup_script.write_text("echo setup failure output\nexit 1\n")
    origin = release_repo.origin_git("rev-parse", "main")

    result = release_repo.release()

    assert result.returncode != 0
    (log,) = (release_repo.root / "tmp/release").glob("*.log")
    assert "setup failure output" in log.read_text()
    (call,) = release_repo.sump_calls.read_text().splitlines()
    assert "--message make release failed: release:" in call
    assert str(release_repo.root / ".worktrees/detached-release") not in release_repo.git(
        "worktree", "list", "--porcelain"
    )
    assert release_repo.git("tag", "--list", "v0.1.1") == ""
    assert release_repo.origin_git("rev-parse", "main") == origin


def test_existing_release_worktree_is_kept(release_repo: ReleaseRepo):
    worktree = release_repo.root / ".worktrees/detached-release"
    release_repo.git("worktree", "add", "--detach", str(worktree), "main")
    (worktree / "untracked").write_text("keep")
    record = release_repo.tmp / "setup-record"
    release_repo.setup_script.write_text(f'touch "{record}"\n')

    result = release_repo.release()

    assert result.returncode != 0
    assert str(worktree) in result.stderr
    assert (worktree / "untracked").read_text() == "keep"
    assert not record.exists()


def test_releases_while_main_moves_and_the_checkout_is_dirty(release_repo: ReleaseRepo):
    """A release succeeds while runners land on `main` and the checkout is dirty, because it works
    in its own worktree and merges the tag back without touching local edits.
    """
    # The check commits to the main checkout, as a runner landing a ticket would.
    release_repo.check_script.write_text(
        f'echo moved > "{release_repo.root}/moved.txt"\n'
        f'git -C "{release_repo.root}" add moved.txt\n'
        f'git -C "{release_repo.root}" commit --quiet -m "landed during release"\n'
    )
    (release_repo.root / "notes.txt").write_text("uncommitted edit\n")
    (release_repo.root / "untracked.txt").write_text("untracked\n")

    result = release_repo.release()

    assert result.returncode == 0, result.stderr
    assert not release_repo.sump_calls.exists()
    assert release_repo.origin_git("log", "-1", "--format=%s", "main").strip() == "Release 0.1.1"
    assert release_repo.origin_git("rev-parse", "v0.1.1^{commit}") == release_repo.origin_git(
        "rev-parse", "main"
    )
    assert '__version__ = "0.1.1"' in (release_repo.root / "src/chitty/__init__.py").read_text()
    changelog = release_repo.origin_git("show", "v0.1.1:CHANGELOG.md")
    assert changelog.index("## v0.1.1") < changelog.index("## v0.1.0")
    local = release_repo.git("log", "--format=%s", "main").splitlines()
    assert "Release 0.1.1" in local
    assert "landed during release" in local
    assert (release_repo.root / "notes.txt").read_text() == "uncommitted edit\n"
    assert (release_repo.root / "untracked.txt").exists()
    assert not (release_repo.root / ".worktrees" / "detached-release").exists()
    assert release_repo.watched.read_text() == "0.1.1"
    assert (release_repo.tmp / "public-checked").read_text() == str(release_repo.root)
    assert (release_repo.tmp / "linux-ran").read_text() == "Release 0.1.1\n"
    pending = release_repo.tmp / "data" / "chitty" / "pending-release"
    assert pending.read_text().strip() == "0.1.1"


def test_failed_linux_check_pushes_nothing_and_removes_the_worktree(release_repo: ReleaseRepo):
    """A failed Linux check stops the release before anything is pushed or tagged, so a build that
    breaks on Linux never reaches PyPI.
    """
    release_repo.linux_script.write_text("exit 1\n")
    main_before = release_repo.git("rev-parse", "main")
    origin_before = release_repo.origin_git("rev-parse", "main")

    result = release_repo.release()

    assert result.returncode != 0
    assert "Linux check failed at 0.1.1" in result.stderr
    assert release_repo.origin_git("rev-parse", "main") == origin_before
    assert release_repo.git("rev-parse", "main") == main_before
    assert release_repo.git("tag", "--list", "v0.1.1") == ""
    assert release_repo.origin_git("tag", "--list", "v0.1.1") == ""
    assert not (release_repo.root / ".worktrees" / "detached-release").exists()
    assert not release_repo.watched.exists()


def test_failed_check_publishes_nothing_and_removes_the_worktree(release_repo: ReleaseRepo):
    """Failed checks stop the release before the Linux check, tag or push, and clean up the
    worktree, so a broken commit is never published.
    """
    release_repo.check_script.write_text("exit 1\n")
    main_before = release_repo.git("rev-parse", "main")
    origin_before = release_repo.origin_git("rev-parse", "main")

    result = release_repo.release()

    assert result.returncode != 0
    assert "checks failed at 0.1.1" in result.stderr
    assert release_repo.git("rev-parse", "main") == main_before
    assert release_repo.origin_git("rev-parse", "main") == origin_before
    assert release_repo.git("tag", "--list", "v0.1.1") == ""
    assert not (release_repo.root / ".worktrees" / "detached-release").exists()
    assert not release_repo.watched.exists()
    assert not (release_repo.tmp / "linux-ran").exists()


def test_failure_writes_a_log_and_captures_it_in_sump_once(release_repo: ReleaseRepo):
    """A failed release prints the path of a full log and records it in `sump` once, so the failure
    can be diagnosed later.
    """
    release_repo.check_script.write_text("echo check output line\nexit 1\n")

    result = release_repo.release()

    assert result.returncode != 0
    (log,) = (release_repo.root / "tmp" / "release").glob("*.log")
    assert f"full log: {log}" in result.stderr
    assert "check output line" in log.read_text()
    assert "checks failed at 0.1.1" in log.read_text()
    (call,) = release_repo.sump_calls.read_text().splitlines()
    assert "capture chitty --message make release failed: release: checks failed" in call
    assert str(log) in call


def test_main_behind_origin_is_refused(release_repo: ReleaseRepo):
    """Release refuses when `main` is behind `origin/main`, so it never publishes a version that
    omits commits already pushed.
    """
    other = release_repo.tmp / "other"
    subprocess.run(["git", "clone", "--quiet", str(release_repo.origin), str(other)], check=True)
    release_repo.git("config", "user.email", "test@example.com", cwd=other)
    release_repo.git("config", "user.name", "Test", cwd=other)
    (other / "elsewhere.txt").write_text("pushed elsewhere\n")
    release_repo.git("add", "elsewhere.txt", cwd=other)
    release_repo.git("commit", "--quiet", "-m", "elsewhere", cwd=other)
    release_repo.git("push", "--quiet", "origin", "main", cwd=other)

    result = release_repo.release()

    assert result.returncode != 0
    assert "main is behind origin/main" in result.stderr
    assert not (release_repo.root / ".worktrees" / "detached-release").exists()
