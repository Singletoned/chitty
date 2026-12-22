import ast
import json
import os
import stat
import subprocess
import sys
import time
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path
from unittest import mock

import pytest
from _pytest.junitxml import mangle_test_address
from click.testing import CliRunner, Result

from chitty.cli import cli as command
from chitty.git import rebase_in_progress
from chitty.run import _land
from chitty.store import NextAction, Repo
from tests.support import (
    CONFIG,
    SourceCopy,
    duplicate_test_runs,
    git,
    isolated_environ,
    label_coverage,
)


@pytest.hookimpl(wrapper=True, tryfirst=True)
def pytest_runtest_protocol(item: pytest.Item) -> Iterator[None]:
    saved_config = os.environ.get("COVERAGE_PROCESS_CONFIG")
    label_coverage(".".join(mangle_test_address(item.nodeid)))
    try:
        return (yield)
    finally:
        label_coverage(None)
        if saved_config is None:
            os.environ.pop("COVERAGE_PROCESS_CONFIG", None)
        else:
            os.environ["COVERAGE_PROCESS_CONFIG"] = saved_config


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


@pytest.fixture(autouse=True)
def isolate_test_directory(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("CHITTY_ROOT", raising=False)


@pytest.fixture(scope="session", autouse=True)
def isolated_data_home(tmp_path_factory: pytest.TempPathFactory) -> Iterator[None]:
    with pytest.MonkeyPatch.context() as monkeypatch:
        monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path_factory.mktemp("data-home")))
        yield


@pytest.fixture(scope="session", autouse=True)
def shadow_root(tmp_path_factory: pytest.TempPathFactory) -> Path:
    global _shadow_root
    _shadow_root = tmp_path_factory.mktemp("path-shadows")
    return _shadow_root


def make_repo(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> RepoDirs:
    """Build the `repo` fixture's repository and isolated environment under `tmp_path`."""
    tmp = tmp_path.resolve()
    root = tmp / "repo"
    root.mkdir()
    (root / "chitty.toml").write_text(CONFIG)
    environ = isolated_environ(os.environ, tmp, _shadow_root)
    for key in os.environ.keys() - environ.keys():
        monkeypatch.delenv(key)
    for key, value in environ.items():
        monkeypatch.setenv(key, value)
    return RepoDirs(tmp, root, tmp / "config")


def make_cli(repo: RepoDirs, monkeypatch: pytest.MonkeyPatch) -> CliRepo:
    """Add the `cli` fixture's terminal width, actor and working directory to `repo`."""
    monkeypatch.setattr("chitty.cli._terminal_columns", lambda: 100)
    monkeypatch.setenv("CHITTY_ACTOR", "test-agent")
    monkeypatch.chdir(repo.root)
    return CliRepo(repo.tmp, repo.root, repo.config_home)


@pytest.fixture
def repo(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> RepoDirs:
    return make_repo(tmp_path, monkeypatch)


@pytest.fixture
def cli(repo: RepoDirs, monkeypatch: pytest.MonkeyPatch) -> CliRepo:
    return make_cli(repo, monkeypatch)


@pytest.fixture
def source(cli: CliRepo) -> SourceCopy:
    """Source-copy helpers on the `cli` repository; tests call `cli.run` for commands."""
    return SourceCopy(cli.root)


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


# Records, from the worktree it runs in, whether the branch already contains `main`.
REPORT = (
    "import subprocess, sys\n"
    "from pathlib import Path\n"
    "merged = subprocess.run(['git', 'merge-base', '--is-ancestor', 'main', 'HEAD']).returncode\n"
    "Path(sys.argv[1]).write_text('merged' if merged == 0 else 'not merged')\n"
)


@dataclass
class ReviewMergeRepo(CliRepo):
    """A Git repository with one ticket, a fake agent and a configurable landing check."""

    logs: Path
    worktree: Path

    def git(self, *args: str, cwd: Path | None = None) -> str:
        return subprocess.run(
            ["git", *args], cwd=cwd or self.root, capture_output=True, check=True, text=True
        ).stdout

    def branch_for_review(self, shared: str | None = None, failures: int = 0) -> None:
        """Commit work on `task-1` and put the ticket in review there."""
        self.git("switch", "--quiet", "-c", "task-1")
        (self.root / "work.txt").write_text("work\n")
        if shared is not None:
            (self.root / "shared.txt").write_text(shared)
        self.git("add", "--all")
        self.git("commit", "--quiet", "-m", "work\n\nTask: TASK-1")
        self.run("edit", "1", "-s", "doing")
        self.run("edit", "1", "-s", "review")
        for number in range(failures):
            self.run(
                "edit",
                "1",
                "-s",
                "doing",
                "--note",
                f"Review failed (work): {number}.",
                "--override-review-independence",
            )
            with mock.patch.dict(
                os.environ, {"GIT_AUTHOR_DATE": f"@{int(time.time()) + 60} +0000"}
            ):
                self.git("commit", "--quiet", "--allow-empty", "-m", "fix review")
            self.run("edit", "1", "-s", "review")
        self.git("switch", "--quiet", "main")

    def move_main(self, shared: str | None = None) -> None:
        (self.root / "main.txt").write_text("from main\n")
        if shared is not None:
            (self.root / "shared.txt").write_text(shared)
        self.git("add", "--all")
        self.git("commit", "--quiet", "-m", "main moved")

    def ticket(self):
        repo = Repo.open(self.worktree)
        return repo.find(repo.resolve("1")).task

    def assert_no_rebase_in_progress(self) -> None:
        assert not rebase_in_progress(self.worktree), "rebase in progress"


@pytest.fixture
def review_repo(cli: CliRepo, monkeypatch: pytest.MonkeyPatch) -> ReviewMergeRepo:
    review = ReviewMergeRepo(
        cli.tmp, cli.root, cli.config_home, cli.tmp / "logs", cli.root / ".worktrees" / "task-1"
    )
    review.logs.mkdir()
    setup = review.tmp / "setup.py"
    setup.write_text(REPORT)
    agent = review.tmp / "bin" / "fake"
    agent.parent.mkdir()
    agent.write_text(
        "#!"
        + sys.executable
        + "\n"
        + REPORT.replace("sys.argv[1]", "sys.argv[3]")
        + "with Path(sys.argv[6]).open('a') as starts:\n"
        "    starts.write(subprocess.check_output(\n"
        "        ['git', 'rev-list', '--merges', '--count', 'main..HEAD'], text=True))\n"
        + "if Path('main.txt').exists():\n"
        "    Path(sys.argv[4]).write_text(Path('main.txt').read_text())\n"
        "path = next(Path('chitty/tasks').glob('TASK-1--*.md'))\n"
        "path.write_text(path.read_text().replace('status: review', 'status: done'))\n"
        "subprocess.run(['git', 'commit', '--allow-empty', '--quiet', '-am', 'reviewed'], "
        "check=True)\n"
        "if 'status: error' in path.read_text():\n"
        "    sys.exit(1)\n"
        "hook = Path(sys.argv[5]).with_name('review_hook')\n"
        "if hook.exists():\n"
        "    subprocess.run([sys.executable, hook.read_text().strip()], check=True)\n"
        "if Path(sys.argv[5]).exists():\n"
        "    root = Path(sys.argv[5]).read_text().strip()\n"
        "    Path(root, 'main-late.txt').write_text('main advanced during review\\n')\n"
        "    subprocess.run(['git', '-C', root, 'add', 'main-late.txt'], check=True)\n"
        "    subprocess.run(['git', '-C', root, 'commit', '--quiet', '-m', 'main advanced'], "
        "check=True)\n"
        "    Path(sys.argv[5] + '_head').write_text(\n"
        "        subprocess.check_output(['git', '-C', root, 'rev-parse', 'HEAD'], text=True))\n"
    )
    agent.chmod(agent.stat().st_mode | stat.S_IXUSR)
    monkeypatch.setenv("PATH", f"{agent.parent}:{os.environ['PATH']}")
    check_script = review.tmp / "landing_check.py"
    holder_code = (
        "import fcntl, subprocess, sys, time\n"
        "from pathlib import Path\n"
        "root, held = map(Path, sys.argv[1:])\n"
        "with (root / '.git/chitty/run/main-checkout.lock').open('w') as lock:\n"
        "    fcntl.flock(lock, fcntl.LOCK_EX)\n"
        "    (root / 'shared.txt').write_text('dirty\\n')\n"
        "    held.write_text('held')\n"
        "    time.sleep(2)\n"
        "    subprocess.run(\n"
        "        ['git', '-C', str(root), 'checkout', '--', 'shared.txt'], check=True\n"
        "    )\n"
    )
    check_script.write_text(
        "import subprocess, sys, time\nfrom pathlib import Path\n"
        "if Path('main-late.txt').exists() or Path('review-marker').exists():\n"
        "    Path(sys.argv[1]).write_text('checked merged main')\n"
        "    if Path(sys.argv[2]).exists():\n"
        "        print('LANDING_MARKER')\n"
        "        raise SystemExit(7)\n"
        "    if Path(sys.argv[3]).exists():\n"
        "        held = Path(sys.argv[3]).with_name('hold_main_held')\n"
        "        held.unlink(missing_ok=True)\n"
        f"        holder = {holder_code!r}\n"
        "        subprocess.Popen(\n"
        "            [sys.executable, '-c', holder,\n"
        "             Path(sys.argv[3]).read_text(), str(held)],\n"
        "            start_new_session=True, stdout=subprocess.DEVNULL,\n"
        "            stderr=subprocess.DEVNULL,\n"
        "        )\n"
        "        deadline = time.monotonic() + 30\n"
        "        while not held.exists() and time.monotonic() < deadline:\n"
        "            time.sleep(0.05)\n"
        "        if not held.exists():\n"
        "            raise SystemExit('main-checkout lock holder did not start')\n"
    )
    config = review.root / "chitty.toml"
    config.write_text(
        config.read_text()
        .replace(
            "autocommit = false",
            f'autocommit = true\nsetup = "{sys.executable} {setup} {review.logs / "setup"}"',
        )
        .replace(
            'agent_command = "pi --chitty-{mode} {id}"',
            f'agent_command = "fake {{mode}} {{id}} {review.logs / "agent"} '
            f"{review.logs / 'main.txt'} {review.logs / 'advance_main'} "
            f'{review.logs / "review-starts"}"',
        )
        .replace(
            'check = "true"',
            f'check = "{sys.executable} {check_script} '
            f"{review.logs / 'landing_check'} {review.logs / 'fail_landing_check'} "
            f'{review.logs / "hold_main"}"',
        )
    )
    review.git("init", "--quiet", "-b", "main")
    review.git("config", "user.email", "test@example.com")
    review.git("config", "user.name", "Test")
    review.git("add", "chitty.toml")
    review.git("commit", "--quiet", "-m", "configure")
    review.run("init")
    (review.root / "shared.txt").write_text("original\n")
    review.git("add", "--all")
    review.git("commit", "--quiet", "-m", "setup")
    review.run("add", "Review me", "-d", "Description.", "-s", "todo")
    return review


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
    cli.run("add", "Claim me", "-d", "Description.", "-s", "todo")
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


@dataclass
class LandingRepo(CliRepo):
    """A git repository on `main` with autocommit on and `TASK-1` checked out in its worktree."""

    ticket: str
    branch: str
    worktree: Path
    main_repo: Repo

    def git(self, *args: str, cwd: Path | None = None) -> str:
        """Run git and return its unstripped stdout."""
        result = subprocess.run(
            ["git", *args], cwd=cwd or self.root, capture_output=True, text=True, check=True
        )
        return result.stdout

    def finish_ticket(self) -> None:
        task = next((self.worktree / "chitty/tasks").glob(f"{self.ticket}--*.md"))
        task.write_text(task.read_text().replace("status: todo", "status: done"))
        self.git("add", str(task), cwd=self.worktree)
        self.git("commit", "--quiet", "-m", "finish", cwd=self.worktree)

    def land(self):
        action = NextAction("review", self.main_repo.resolve(self.ticket))
        return _land(self.main_repo, self.worktree, action, "true", "true")


def make_landing(cli: CliRepo, prefix: str) -> LandingRepo:
    """Turn a fresh `cli` repository into a landing repository."""

    def run_git(*args: str) -> None:
        subprocess.run(["git", *args], cwd=cli.root, capture_output=True, text=True, check=True)

    run_git("init", "--quiet", "-b", "main")
    run_git("config", "user.email", "test@example.com")
    run_git("config", "user.name", "Test")
    config = cli.root / "chitty.toml"
    config.write_text(config.read_text().replace('prefix = "TASK"', f'prefix = "{prefix}"'))
    cli.run("add", "Landing", "-d", "Description.", "-s", "todo")
    config.write_text(
        config.read_text()
        .replace("autocommit = false", "autocommit = true")
        .replace('check = "true"', 'setup = "true"\ncheck = "true"')
    )
    (cli.root / ".gitignore").write_text(".worktrees/\n")
    run_git("add", "--all")
    run_git("commit", "--quiet", "-m", "base")
    ticket = f"{prefix}-1"
    branch = ticket.lower()
    run_git("branch", branch)
    worktree = cli.root / ".worktrees" / branch
    run_git("worktree", "add", "--quiet", str(worktree), branch)
    return LandingRepo(
        cli.tmp, cli.root, cli.config_home, ticket, branch, worktree, Repo.open(cli.root)
    )


def new_landing(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, prefix: str = "TASK"
) -> LandingRepo:
    """Build a separate landing repository, with its own environment, under `tmp_path`."""
    return make_landing(make_cli(make_repo(tmp_path, monkeypatch), monkeypatch), prefix)


@pytest.fixture
def landing(cli: CliRepo) -> LandingRepo:
    return make_landing(cli, "TASK")
