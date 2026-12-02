import ast
import json
import os
import stat
import sys
from dataclasses import dataclass
from pathlib import Path

import pytest
from click.testing import CliRunner, Result

from chitty.cli import cli as command
from tests.support import CONFIG, duplicate_test_runs, git, isolated_environ


def pytest_collection_modifyitems(items: list[pytest.Item]) -> None:
    """Refuse a test collected more than once, such as an imported or inherited copy."""
    groups = duplicate_test_runs(
        (item.nodeid, (getattr(obj, "__func__", obj), item.name))
        for item in items
        if (obj := getattr(item, "obj", None)) is not None
    )
    if groups:
        listed = "\n".join("  " + ", ".join(group) for group in groups)
        raise pytest.UsageError(f"tests collected more than once:\n{listed}")


@dataclass
class RepoDirs:
    tmp: Path
    root: Path
    config_home: Path


@dataclass
class CliRepo(RepoDirs):
    def run(self, *args: str, exit_code: int = 0) -> Result:
        result = CliRunner().invoke(command, list(args), catch_exceptions=False)
        assert result.exit_code == exit_code, result.output
        return result

    def json(self, *args: str):
        return json.loads(self.run(*args, "--json").stdout)


@pytest.fixture
def repo(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> RepoDirs:
    tmp = tmp_path.resolve()
    root = tmp / "repo"
    root.mkdir()
    (root / "chitty.toml").write_text(CONFIG)
    environ = isolated_environ(os.environ, tmp)
    for key in os.environ.keys() - environ.keys():
        monkeypatch.delenv(key)
    for key, value in environ.items():
        monkeypatch.setenv(key, value)
    return RepoDirs(tmp, root, tmp / "config")


@pytest.fixture
def cli(repo: RepoDirs, monkeypatch: pytest.MonkeyPatch) -> CliRepo:
    monkeypatch.setattr("chitty.cli._terminal_columns", lambda: 100)
    monkeypatch.setenv("CHITTY_ACTOR", "test-agent")
    monkeypatch.chdir(repo.root)
    return CliRepo(repo.tmp, repo.root, repo.config_home)


# argv: `fake-agent {mode} {id} {prompt} [-c ...]`. The fake edits the ticket
# named by argv[2], commits the edit, and logs its argv to the invocation log.
FAKE_AGENT = """#!{python}
import subprocess, sys
from pathlib import Path
with Path({log!r}).open("a") as stream:
    stream.write(repr(sys.argv[1:]) + "\\n")
ticket = sys.argv[2]
continued = "-c" in sys.argv[3:]
path = next(Path("chitty/tasks").glob(f"{{ticket}}--*.md"))
text = path.read_text()
repairing = "status: error" in text
{edit}
path.write_text(text)
subprocess.run(["git", "add", str(path)], check=True)
if repairing and "status: review" in text:
    Path("repair.py").write_text("fixed = True\\n")
    subprocess.run(["git", "add", "repair.py"], check=True)
subprocess.run(["git", "commit", "--quiet", "--allow-empty", "-m", "agent"], check=True)
"""


def write_executable(path: Path, text: str) -> None:
    path.write_text(text)
    path.chmod(path.stat().st_mode | stat.S_IXUSR)


@dataclass
class RunnerRepo(CliRepo):
    """A git repository whose runner starts `fake-agent` from `bindir`."""

    bindir: Path
    invocations: Path

    def git(self, *args: str) -> str:
        return git(self.root, *args)

    def write_fake(self, edit: str) -> None:
        write_executable(
            self.bindir / "fake-agent",
            FAKE_AGENT.format(python=sys.executable, log=str(self.invocations), edit=edit),
        )

    def invocations_seen(self) -> list[list[str]]:
        if not self.invocations.exists():
            return []
        return [ast.literal_eval(line) for line in self.invocations.read_text().splitlines()]

    def ticket(self) -> str:
        return self.json("add", "Continue ticket", "-d", "Description.", "-s", "todo")["id"]

    def set_agent_command(self, command: str) -> None:
        config = self.root / "chitty.toml"
        config.write_text(
            config.read_text().replace(
                'agent_command = "fake-agent {mode} {id} {prompt}"', f'agent_command = "{command}"'
            )
        )
        self.git("add", "chitty.toml")
        self.git("commit", "--quiet", "-m", f"agent command {command}")


@pytest.fixture
def runner(cli: CliRepo, monkeypatch: pytest.MonkeyPatch) -> RunnerRepo:
    config = cli.root / "chitty.toml"
    config.write_text(
        config.read_text()
        .replace("autocommit = false", 'autocommit = true\nsetup = "true"')
        .replace(
            'agent_command = "pi --chitty-{mode} {id}"',
            'agent_command = "fake-agent {mode} {id} {prompt}"',
        )
    )
    git(cli.root, "init", "--quiet", "-b", "main")
    git(cli.root, "config", "user.email", "test@example.com")
    git(cli.root, "config", "user.name", "Test")
    git(cli.root, "add", "--all")
    git(cli.root, "commit", "--quiet", "-m", "setup")
    bindir = cli.tmp / "bin"
    bindir.mkdir()
    monkeypatch.setenv("PATH", f"{bindir}:{os.environ.get('PATH', '')}")
    return RunnerRepo(cli.tmp, cli.root, cli.config_home, bindir, cli.tmp / "invocations.log")


CLAIM_AGENT = """#!{python}
from pathlib import Path
import subprocess, sys
logs = Path(sys.argv[3])
ticket = next(Path('chitty/tasks').glob('TASK-1--*.md'))
(logs / 'agent').write_text(ticket.read_text())
head = subprocess.check_output(['git', 'rev-parse', 'HEAD'], text=True)
(logs / 'head').write_text(head)
show = subprocess.check_output(['chitty', 'show', 'TASK-1', '--json'], cwd=logs.parent, text=True)
(logs / 'show').write_text(show)
"""


@dataclass
class ClaimsRepo(CliRepo):
    """A git repository with todo `TASK-1` and a runner agent `fake` that logs to `logs`."""

    logs: Path

    def git(self, *args: str, cwd: Path | None = None) -> str:
        return git(cwd or self.root, *args)

    def ticket(self, root: Path) -> Path:
        return next((root / "chitty/tasks").glob("TASK-1--*.md"))

    def worktree(self) -> Path:
        self.git("branch", "task-1", "main")
        worktree = self.root / ".worktrees/task-1"
        self.git("worktree", "add", str(worktree), "task-1")
        return worktree


@pytest.fixture
def claims(cli: CliRepo, monkeypatch: pytest.MonkeyPatch) -> ClaimsRepo:
    root = cli.root
    config = root / "chitty.toml"
    config.write_text(
        config.read_text().replace("autocommit = false", 'autocommit = true\nsetup = "true"')
    )
    git(root, "init", "--quiet", "-b", "main")
    git(root, "config", "user.email", "test@example.com")
    git(root, "config", "user.name", "Test")
    git(root, "add", "chitty.toml")
    git(root, "commit", "--quiet", "-m", "configure")
    cli.run("init")
    cli.run("add", "Claim me", "-d", "Description.")
    logs = root / "logs"
    logs.mkdir()
    config.write_text(
        config.read_text().replace(
            'agent_command = "pi --chitty-{mode} {id}"',
            f'agent_command = "fake {{mode}} {{id}} {logs}"',
        )
    )
    fake = root / "bin" / "fake"
    fake.parent.mkdir()
    write_executable(fake, CLAIM_AGENT.format(python=sys.executable))
    git(root, "add", "--all")
    git(root, "commit", "--quiet", "-m", "initial")
    monkeypatch.setenv("PATH", f"{fake.parent}:{os.environ['PATH']}")
    return ClaimsRepo(cli.tmp, root, cli.config_home, logs)


@dataclass
class DoingRepo(CliRepo):
    """A git repository with autocommit on and `TASK-1` in `doing`, not yet branched."""

    worktree: Path

    def git(self, *args: str, cwd: Path | None = None) -> str:
        return git(cwd or self.root, *args)

    def make_worktree(self) -> None:
        self.git("worktree", "add", "-b", "task-1", str(self.worktree), "main")
        os.chdir(self.worktree)

    def dirty(self) -> None:
        (self.worktree / "left.py").write_text("work in progress\n")


@pytest.fixture
def doing(cli: CliRepo) -> DoingRepo:
    config = cli.root / "chitty.toml"
    config.write_text(config.read_text().replace("autocommit = false", "autocommit = true"))
    git(cli.root, "init", "-b", "main")
    git(cli.root, "config", "user.email", "test@example.com")
    git(cli.root, "config", "user.name", "Test")
    git(cli.root, "add", "--all")
    git(cli.root, "commit", "-m", "setup")
    cli.run("add", "One", "-d", "x", "-s", "todo")
    cli.run("edit", "TASK-1", "-s", "doing")
    return DoingRepo(cli.tmp, cli.root, cli.config_home, cli.root / ".worktrees" / "task-1")
