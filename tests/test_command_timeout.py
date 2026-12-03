import json
import os
import shlex
import subprocess
import sys
from collections.abc import Iterator
from unittest.mock import patch

import pytest

from chitty.commands import CommandTimedOut, run_logged
from tests.conftest import CliRepo
from tests.test_next import NextRepo


@pytest.fixture
def timeout_repo(cli: CliRepo) -> Iterator[NextRepo]:
    # Restore the whole environment after each test, as the old test classes did.
    with patch.dict(os.environ):
        repo = NextRepo(cli.tmp, cli.root, cli.config_home)
        yield repo
        for cleanup in reversed(repo.cleanups):
            cleanup()


def test_logged_timeout_and_disabled_timeout(timeout_repo: NextRepo):
    """`run_logged` kills the whole process tree on timeout and logs it, and a timeout of 0 disables
    the limit, so a hung command never stalls the runner.
    """
    timeout_repo.git("init", "--quiet")
    script = timeout_repo.tmp / "slow.py"
    pids = timeout_repo.tmp / "pids"
    script.write_text(
        "import os, subprocess, sys\n"
        "from pathlib import Path\n"
        "child = subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(5)'])\n"
        "Path(sys.argv[1]).write_text(f'{os.getpid()} {child.pid}')\n"
        "print('marker', end='', flush=True)\n"
        "child.wait()\n"
        "raise SystemExit(7)\n"
    )
    command = shlex.join([sys.executable, str(script), str(pids)])
    with pytest.raises(CommandTimedOut) as raised:
        run_logged("setup", command, timeout_repo.root, 1)
    assert str(raised.value) == "setup timed out after 1 seconds; output in `.chitty/check.log`"
    log = (timeout_repo.root / ".chitty/check.log").read_bytes()
    assert log == f"# chitty setup: {command}\nmarker\n# timed out after 1 seconds\n".encode()
    for pid in pids.read_text().split():
        result = subprocess.run(
            ["ps", "-p", pid, "-o", "stat="], capture_output=True, text=True, check=False
        )
        assert not result.stdout.strip() or result.stdout.strip().startswith("Z")
    assert run_logged("setup", command, timeout_repo.root, 0) == 7
    assert (timeout_repo.root / ".chitty/check.log").read_bytes().endswith(b"marker\n# exit 7\n")


def slow_project(timeout_repo: NextRepo, phase):
    script = timeout_repo.tmp / "slow.py"
    script.write_text("import time\nprint('slow', flush=True)\ntime.sleep(5)\n")
    timeout_repo.check_project(f"{sys.executable} {script}" if phase == "check" else "true")
    config = timeout_repo.root / "chitty.toml"
    text = config.read_text().replace("autocommit = true", "autocommit = true\ncommand_timeout = 1")
    if phase == "setup":
        text = text.replace('setup = "true"', f"setup = {json.dumps(f'{sys.executable} {script}')}")
    config.write_text(text)


def test_todo_setup_timeout(timeout_repo: NextRepo):
    """A setup that times out before a `todo` ticket starts marks it as a runner error, so no agent
    starts on a broken setup.
    """
    assert_todo_timeout(timeout_repo, "setup")


def test_todo_check_timeout(timeout_repo: NextRepo):
    """A check that times out before a `todo` ticket starts marks it as a runner error, so no agent
    starts on an unchecked branch.
    """
    assert_todo_timeout(timeout_repo, "check")


def assert_todo_timeout(timeout_repo: NextRepo, phase):
    slow_project(timeout_repo, phase)
    timeout_repo.commit_ticket("Todo", "todo")
    marker = timeout_repo.tmp / "agent-started"
    timeout_repo.install_fake_pi(
        f"from pathlib import Path\nPath({str(marker)!r}).write_text('yes')\n"
    )
    result = timeout_repo.run("run", "--mode", "work")
    assert result.stdout == "TASK-1: todo → error\n", result.stderr
    assert not marker.exists()
    ticket = timeout_repo.git("show", "task-1:chitty/tasks/TASK-1--todo.md")
    assert f"Runner error ({phase}): {phase} timed out after 1 seconds" in ticket
    log = (timeout_repo.root / ".worktrees/task-1/.chitty/check.log").read_text()
    assert log.endswith("# timed out after 1 seconds\n")


def test_doing_check_timeout_continues(timeout_repo: NextRepo):
    """A check timeout on a `doing` ticket is noted and the agent still runs, so it can fix the slow
    check itself.
    """
    slow_project(timeout_repo, "check")
    timeout_repo.commit_ticket("Doing", "doing")
    timeout_repo.git("branch", "task-1")
    marker = timeout_repo.tmp / "agent-started"
    timeout_repo.install_fake_pi(
        "from pathlib import Path\nimport subprocess\n"
        f"Path({str(marker)!r}).write_text('yes')\n"
        "path = next(Path('chitty/tasks').glob('*.md'))\n"
        "path.write_text(path.read_text().replace('status: doing', 'status: review'))\n"
        "subprocess.run(['git', 'add', str(path)], check=True)\n"
        "subprocess.run(['git', 'commit', '--quiet', '-m', 'review'], check=True)\n"
    )
    result = timeout_repo.run("run", "--mode", "work")
    assert result.stdout == "TASK-1: doing → review\n", result.stderr
    assert marker.exists()
    ticket = timeout_repo.git("show", "task-1:chitty/tasks/TASK-1--doing.md")
    assert "Check failed before this session: check timed out" in ticket
