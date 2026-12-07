import json
import os
import shlex
import subprocess
import sys
from pathlib import Path

import pytest

import chitty
from chitty.model import parse
from tests.conftest import CliRepo
from tests.support import git


class ColdReadCommandRepo(CliRepo):
    def set_up(self) -> None:
        config = self.root / "chitty.toml"
        config.write_text(config.read_text().replace('project = "repo"\n', ""))
        self.run("add", "Fixture", "-d", "Fixture description", "-s", "planning")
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


def test_reader_runs_read_only(cli: CliRepo):
    cli.run("add", "Fixture", "-d", "Fixture description", "-s", "cold-read")
    script = cli.tmp / "reader.py"
    record = cli.tmp / "record.json"
    script.write_text(
        "import json, subprocess\n"
        "from pathlib import Path\n"
        "result = subprocess.run(['chitty', 'note', 'TASK-1', 'probe'], "
        "capture_output=True, text=True, check=False)\n"
        f"Path({str(record)!r}).write_text(json.dumps("
        "[result.returncode, result.stdout + result.stderr]))\n"
    )
    command = f"{shlex.quote(sys.executable)} {shlex.quote(str(script))} {{prompt}}"
    config = cli.root / "chitty.toml"
    config.write_text(
        config.read_text().replace(
            'workflow = "runner"',
            f'workflow = "runner"\ncold_read_command = {json.dumps(command)}',
        )
    )
    cli.run("cold-read", "TASK-1")
    status, output = json.loads(record.read_text())
    assert status != 0
    assert "CHITTY_READ_ONLY" in output


@pytest.fixture
def reader(cli: CliRepo) -> ColdReadCommandRepo:
    case = ColdReadCommandRepo(cli.tmp, cli.root, cli.config_home)
    case.set_up()
    return case


def test_runs_reader_with_prompt_and_checkout_executable(
    reader: ColdReadCommandRepo,
):
    """`chitty cold-read` passes the reader the cold-read guide plus the doubts and this checkout's
    `chitty`, and records the read, so the reader sees the right prompt and version.
    """
    reader.configure(reader.command() + " {id} {prompt}")
    reader.run("edit", "TASK-1", "-s", "cold-read")
    expected = reader.invoke("guide", "cold-read", "TASK-1")
    assert expected.returncode == 0, expected.stderr
    path = next((reader.root / "chitty/tasks").glob("TASK-1--*.md"))
    before = parse(path.read_text())
    result = reader.invoke("cold-read", "TASK-1", "the fixture")
    assert result.returncode == 0, result.stderr
    assert "FINDINGS" in result.stdout
    args, executable = json.loads(reader.record.read_text())
    assert args == [
        "TASK-1",
        f"chitty-session: role=cold-read ticket=TASK-1 version={chitty.__version__}\n\n"
        + expected.stdout
        + "\n\nThe planner doubts: the fixture",
    ]
    assert executable == os.path.realpath(Path(sys.executable).parent / "chitty")
    after = parse(path.read_text())
    before_history = before.section("History")
    after_history = after.section("History")
    assert before_history is not None and after_history is not None
    assert after_history.count(": cold read") == 1
    assert after.frontmatter.status == "planning"


def test_reader_stdin_is_closed(reader: ColdReadCommandRepo):
    reader.script.write_text(
        "import os\nfrom pathlib import Path\n"
        f"Path({str(reader.record)!r}).write_text("
        "str(os.fstat(0).st_rdev == os.stat(os.devnull).st_rdev))\n"
    )
    reader.configure(reader.command() + " {prompt}")
    with subprocess.Popen(
        [str(Path(sys.executable).parent / "chitty"), "cold-read", "TASK-1"],
        cwd=reader.root,
        stdin=subprocess.PIPE,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    ) as process:
        assert process.wait(timeout=60) == 0
    assert reader.record.read_text() == "True"


def test_reader_runs_in_current_checkout(reader: ColdReadCommandRepo):
    reader.script.write_text(
        "import os\nfrom pathlib import Path\n"
        f"Path({str(reader.record)!r}).write_text(os.getcwd())\n"
    )
    reader.configure(reader.command() + " {prompt}")
    git(reader.root, "init", "--quiet", "-b", "main")
    git(reader.root, "config", "user.email", "test@example.com")
    git(reader.root, "config", "user.name", "Test")
    git(reader.root, "add", ".")
    git(reader.root, "commit", "--quiet", "-m", "planning ticket")
    worktree = reader.tmp / "plan-worktree"
    git(reader.root, "worktree", "add", "--quiet", "-b", "plan/test", str(worktree))
    work_ticket = next((worktree / "chitty/tasks").glob("TASK-1--*.md"))
    work_ticket.write_text(
        parse(work_ticket.read_text()).with_field("status", "cold-read").render()
    )
    git(worktree, "add", ".")
    git(worktree, "commit", "--quiet", "-m", "cold-read ticket")

    result = reader.invoke("cold-read", "TASK-1")
    assert result.returncode == 0, result.stderr
    assert Path(reader.record.read_text()).resolve() == reader.root.resolve()
    main_ticket = next((reader.root / "chitty/tasks").glob("TASK-1--*.md"))
    work_ticket = worktree / main_ticket.relative_to(reader.root)
    assert ": cold read" not in (parse(work_ticket.read_text()).section("History") or "")
    assert ": cold read" in (parse(main_ticket.read_text()).section("History") or "")


@pytest.mark.parametrize("exit_code", [0, 3])
def test_records_successful_read(reader: ColdReadCommandRepo, exit_code: int):
    reader.script.write_text(f"raise SystemExit({exit_code})\n")
    reader.configure(reader.command() + " {prompt}")
    result = reader.invoke("cold-read", "TASK-1")
    assert result.returncode == exit_code, result.stderr
    path = next((reader.root / "chitty/tasks").glob("TASK-1--*.md"))
    assert (parse(path.read_text()).section("History") or "").count(": cold read") == int(
        exit_code == 0
    )


def test_unconfigured_error_names_both_routes(reader: ColdReadCommandRepo):
    """Without `cold_read_command`, `chitty cold-read` explains how to configure it and how to cold-
    read by hand, so the planner is never stuck.
    """
    result = reader.invoke("cold-read", "TASK-1")
    assert result.returncode == 1, result.stderr
    assert "chitty.toml" in result.stderr
    assert 'cold_read_command = "pi -p {prompt}"' in result.stderr
    assert "chitty guide cold-read TASK-1" in result.stderr
    assert "ticket in cold-read in this checkout" in result.stderr
    assert "fresh cheap-model agent" in result.stderr
    assert not reader.record.exists()


def test_invalid_commands(reader: ColdReadCommandRepo, subtests: pytest.Subtests):
    """A missing, `{prompt}`-less or unparsable `cold_read_command` fails with a plain error naming
    the setting, not a traceback.
    """
    original = (reader.root / "chitty.toml").read_text()
    for command in (None, reader.command(), "'unbalanced {prompt}"):
        with subtests.test(command=command):
            (reader.root / "chitty.toml").write_text(original)
            if command is not None:
                reader.configure(command)
            result = reader.invoke("cold-read", "TASK-1")
            assert result.returncode == 1, result.stderr
            assert "cold_read_command" in result.stderr
            assert "Traceback" not in result.stderr
            assert not reader.record.exists()


@pytest.mark.parametrize("start", ["planning", "cold-read"])
def test_moves_ticket_around_a_passing_read(reader: ColdReadCommandRepo, start: str):
    reader.configure(reader.command() + " {prompt}")
    if start == "cold-read":
        reader.run("edit", "TASK-1", "-s", start)
    path = next((reader.root / "chitty/tasks").glob("TASK-1--*.md"))
    before = (parse(path.read_text()).section("History") or "").count("→ cold-read")
    result = reader.invoke("cold-read", "TASK-1")
    assert result.returncode == 0, result.stderr
    assert reader.record.exists()
    task = parse(path.read_text())
    assert task.frontmatter.status == "planning"
    assert (task.section("History") or "").count("→ cold-read") - before == (start == "planning")


def test_status_refusal_and_exit_code(reader: ColdReadCommandRepo, subtests: pytest.Subtests):
    reader.configure(reader.command() + " {prompt}")
    path = next((reader.root / "chitty/tasks").glob("TASK-1--*.md"))
    original = path.read_text()
    for status in (
        "backlog",
        "to-plan",
        "to-approve",
        "todo",
        "doing",
        "blocked",
        "error",
        "review",
        "done",
        "dropped",
    ):
        with subtests.test(status=status):
            path.write_text(parse(original).with_field("status", status).render())
            before = path.read_text()
            result = reader.invoke("cold-read", "TASK-1")
            assert result.returncode == 1, result.stderr
            assert status in result.stderr
            assert not reader.record.exists()
            assert path.read_text() == before
    path.write_text(original)
    reader.script.write_text("raise SystemExit(3)\n")
    result = reader.invoke("cold-read", "TASK-1")
    assert result.returncode == 3
    assert (
        "TASK-1 stays in cold-read; rerun chitty cold-read TASK-1, or move it to planning"
        in result.stderr
    )
    assert parse(path.read_text()).frontmatter.status == "cold-read"
    reader.script.write_text("print('success')\n")
    result = reader.invoke("cold-read", "TASK-1")
    assert result.returncode == 0, result.stderr
    task = parse(path.read_text())
    assert task.frontmatter.status == "planning"
    assert (task.section("History") or "").count("→ cold-read") == 1
