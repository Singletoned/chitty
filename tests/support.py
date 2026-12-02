import os
import subprocess
import tempfile
import textwrap
import unittest
from collections.abc import Hashable, Iterable, Mapping
from dataclasses import dataclass
from pathlib import Path
from unittest import mock

from chitty.config import CHITTY_VERSION

CONFIG = textwrap.dedent(
    f"""
    format = 1
    default_context = "tasks"
    chitty_version = "{CHITTY_VERSION}"
    workflow = "runner"
    autocommit = false
    check = "true"
    agent_command = "pi --chitty-{{mode}} {{id}}"

    [contexts.tasks]
    prefix = "TASK"

    [contexts.human]
    prefix = "HUMAN"
    """
).lstrip()


def isolated_environ(environ: Mapping[str, str], tmp: Path) -> dict[str, str]:
    excluded = {
        "CHITTY_ROOT",
        "CHITTY_ACTOR",
        "CLAUDE_CODE_SESSION_ID",
        "PI_CODING_AGENT",
        "CHITTY_PI_SESSION_ID",
        "PI_SESSION_ID",
        "CODEX_THREAD_ID",
        "CODEX_SESSION_ID",
        "ANTIGRAVITY_CONVERSATION_ID",
    }
    result = {k: v for k, v in environ.items() if k not in excluded}
    result["HOME"] = str(tmp / "home")
    result["XDG_CONFIG_HOME"] = str(tmp / "config")
    result["XDG_DATA_HOME"] = str(tmp / "data")
    result["GIT_CONFIG_COUNT"] = "1"
    result["GIT_CONFIG_KEY_0"] = "init.defaultBranch"
    result["GIT_CONFIG_VALUE_0"] = "main"
    return result


def git(root: Path, *args: str) -> str:
    """Run git in `root` and return its stripped stdout."""
    return subprocess.run(
        ["git", *args], cwd=root, check=True, capture_output=True, text=True
    ).stdout.strip()


def commit_all(root: Path) -> None:
    git(root, "add", "--all")
    git(root, "commit", "--quiet", "--allow-empty", "-m", "fixture")


def init_git(root: Path) -> None:
    git(root, "init", "--quiet")
    git(root, "config", "user.email", "test@example.com")
    git(root, "config", "user.name", "Test")
    git(root, "branch", "-M", "main")
    commit_all(root)


def ticket_file(
    root: Path, location: str, task_id: str, text: str = "Fixture.", *, provisional: bool = False
) -> Path:
    """Write a minimal ticket to `chitty/<location>/` and return its path."""
    path = root / "chitty" / location / f"{task_id}--example.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    flag = "provisional: true\n" if provisional else ""
    path.write_text(
        f"---\ntitle: example\nstatus: todo\ncreated: 2026-01-01\n{flag}---\n"
        f"\n## Description\n\n{text}\n"
    )
    return path


@dataclass
class SourceCopy:
    """Git history in `root` that makes ticket source copies conflict in known ways."""

    root: Path

    def git(self, *args: str) -> str:
        return git(self.root, *args)

    def init_git(self) -> None:
        init_git(self.root)

    def commit(self) -> None:
        commit_all(self.root)

    def file(self, number: int | str, title: str = "original") -> Path:
        path = self.root / f"chitty/tasks/TASK-{number}--example.md"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(
            f"---\ntitle: {title}\nstatus: todo\ncreated: 2026-01-01\n---\n"
            "\n## Description\n\nFixture.\n"
        )
        return path

    def setup_base(self) -> None:
        self.init_git()
        self.file(1)
        self.file(2)
        self.file(3)
        self.commit()

    def branch(self) -> None:
        self.git("checkout", "-b", "task-1")
        self.file(1, "branch")
        self.commit()

    def setup_diverged(self) -> None:
        self.setup_base()
        self.branch()
        self.git("update-ref", "refs/remotes/origin/task-1", self.git("rev-parse", "HEAD"))
        self.git("reset", "--hard", "main")
        self.file(1, "local")
        self.commit()
        self.git("checkout", "main")

    def setup_changed_both(self) -> None:
        self.setup_base()
        self.branch()
        self.git("checkout", "main")
        self.file(1, "main")
        self.commit()

    def setup_orphan(self) -> None:
        self.setup_base()
        self.git("checkout", "--orphan", "task-1")
        self.file(1, "orphan")
        self.commit()
        self.git("checkout", "main")

    def setup_malformed_branch(self) -> None:
        self.setup_base()
        self.git("checkout", "-b", "task-1")
        path = self.file(1)
        path.write_text(path.read_text().replace("\n---\n", "\n", 1))
        self.commit()
        self.git("checkout", "main")


def duplicate_test_runs(items: Iterable[tuple[str, Hashable]]) -> list[list[str]]:
    """Group node IDs that share a key, for every key seen more than once.

    Groups keep input order and are ordered by their key's first appearance.
    """
    groups: dict[Hashable, list[str]] = {}
    for node_id, key in items:
        groups.setdefault(key, []).append(node_id)
    return [node_ids for node_ids in groups.values() if len(node_ids) > 1]


class RepoTestCase(unittest.TestCase):
    """Each test gets a fresh repo and XDG config/data homes in a temp dir."""

    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.tmp = Path(directory.name).resolve()
        self.root = self.tmp / "repo"
        self.root.mkdir()
        (self.root / "chitty.toml").write_text(CONFIG)
        self.config_home = self.tmp / "config"
        environ = isolated_environ(os.environ, self.tmp)
        patcher = mock.patch.dict(os.environ, environ, clear=True)
        patcher.start()
        self.addCleanup(patcher.stop)


@dataclass
class CrossBranch:
    root: Path
    path: Path
    commit_seconds: int = 0

    def git(self, *args: str, cwd: Path | None = None) -> None:
        subprocess.run(["git", *args], cwd=cwd or self.root, check=True, capture_output=True)

    def commit(self, message: str, cwd: Path | None = None) -> None:
        self.commit_seconds += 1
        environment = {
            **os.environ,
            "GIT_AUTHOR_DATE": f"2026-10-23T00:00:{self.commit_seconds:02}+00:00",
            "GIT_COMMITTER_DATE": f"2026-10-23T00:00:{self.commit_seconds:02}+00:00",
        }
        self.git("add", "--all", cwd=cwd)
        subprocess.run(
            ["git", "commit", "--quiet", "-m", message],
            cwd=cwd or self.root,
            check=True,
            capture_output=True,
            env=environment,
        )

    def claim_on_worker(self, worktree: Path | None = None) -> None:
        root = worktree or self.root
        path = root / "chitty/tasks/TASK-1--task.md"
        path.write_text(path.read_text().replace("status: todo", "status: doing"))
        self.commit("claim task", cwd=worktree)
