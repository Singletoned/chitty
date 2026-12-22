import json
import stat
import subprocess
import sys
from pathlib import Path

import pytest

import chitty
from chitty.errors import ChittyError
from chitty.locks import triage_lock
from chitty.store import Repo, guide
from tests.conftest import CliRepo


class RunTriageRepo(CliRepo):
    def script(self, name, body):
        path = self.tmp / name
        path.write_text(f"#!{sys.executable}\n" + body)
        path.chmod(path.stat().st_mode | stat.S_IXUSR)
        return path

    def setup_runner(self, output="errors", source_exit=0, agent_exit=0):
        self.calls = self.tmp / "calls"
        self.source_calls = self.tmp / "source-calls"
        self.report = self.tmp / "report"
        source = self.script(
            "source",
            "from pathlib import Path\nimport sys\n"
            f"Path({str(self.source_calls)!r}).write_text('called')\n"
            f"print({output!r})\nsys.exit({source_exit})\n",
        )
        executable = Path(sys.executable).parent / "chitty"
        agent = self.script(
            "agent",
            f"""import json, os, subprocess, sys
from pathlib import Path
with open({str(self.calls)!r}, 'a') as f:
    f.write(json.dumps([os.getcwd(), sys.argv[1:]]) + '\\n')
if sys.argv[1] == 'triage':
    if {agent_exit}:
        sys.exit({agent_exit})
    subprocess.run([{str(executable)!r}, 'add', 'Found bug', '-d', 'Error', '-s', 'todo',
                    '-l', 'bug'], check=True)
else:
    subprocess.run([{str(executable)!r}, 'edit', 'TASK-1', '-s', 'blocked',
                    '--note', 'Test obstacle'], check=True)
""",
        )
        reporter = self.script(
            "reporter",
            "import sys\nfrom pathlib import Path\n"
            f"Path({str(self.report)!r}).write_text(sys.argv[1])\n",
        )
        config = self.root / "chitty.toml"
        text = config.read_text().replace(
            "autocommit = false",
            f"autocommit = true\nsetup = 'true'\nerror_source = '{source}'\n"
            f"triage_model = 'test/model'\nerror_reporter = '{reporter} {{context}}'",
        )
        text = text.replace(
            'agent_command = "pi --chitty-{mode} {id}"',
            f'agent_command = "{agent} {{mode}} {{prompt}}"',
        )
        config.write_text(text)
        for args in (
            ("init", "--quiet"),
            ("branch", "-M", "main"),
            ("config", "user.email", "test@example.com"),
            ("config", "user.name", "Test"),
            ("add", "--all"),
            ("commit", "--quiet", "-m", "setup"),
        ):
            subprocess.run(["git", *args], cwd=self.root, check=True, capture_output=True)

    def calls_read(self):
        return [json.loads(line) for line in self.calls.read_text().splitlines()]


@pytest.fixture
def triage(cli: CliRepo) -> RunTriageRepo:
    case = RunTriageRepo(cli.tmp, cli.root, cli.config_home)
    return case


def test_source_output_starts_one_triage_session_before_selection(triage: RunTriageRepo):
    """Output from `error_source` starts one triage session, with the triage guide, the errors and
    `triage_model`, before any ticket is picked.
    """
    triage.setup_runner(output="  an error  ")
    triage.run("run", "--mode", "work")
    calls = triage.calls_read()
    assert [call[1][0] for call in calls] == ["triage", "work"]
    assert calls[0][0] == str(triage.root)
    prompt = calls[0][1][1]
    repo = Repo.open(triage.root)
    assert prompt.startswith(
        f"chitty-session: role=triage project=repo version={chitty.__version__}\n\n"
        + guide("triage", None, directory=triage.root, workflow=repo.config.workflow)
    )
    assert prompt.endswith("an error")
    assert calls[0][1][2:] == ["--model", "test/model"]
    assert "bug" in triage.json("show", "TASK-1")["labels"]


def test_named_agent_triage_does_not_receive_default_model(triage: RunTriageRepo):
    triage.setup_runner()
    config = triage.root / "chitty.toml"
    text = config.read_text()
    command = next(line for line in text.splitlines() if line.startswith("agent_command = "))
    config.write_text(text + f"\n[agent_commands]\nchosen = {command.split(' = ', 1)[1]}\n")
    subprocess.run(["git", "add", "chitty.toml"], cwd=triage.root, check=True)
    subprocess.run(["git", "commit", "--quiet", "-m", "named agent"], cwd=triage.root, check=True)
    triage.run("run", "--agent", "chosen")
    assert triage.calls_read()[0][1][2:] == []


def test_failing_source_or_triage_session_stops_the_run(
    triage: RunTriageRepo, subtests: pytest.Subtests
):
    """A failing `error_source` or triage session stops the run and reports it, so errors are not
    silently skipped.
    """
    for source_exit, agent_exit, setting, status in (
        (3, 0, "error_source", 3),
        (0, 4, "agent_command", 4),
    ):
        with subtests.test(setting=setting):
            # Each subtest needs a fresh repository.
            if (triage.root / ".git").exists():
                import shutil

                shutil.rmtree(triage.root / ".git")
            triage.setup_runner(source_exit=source_exit, agent_exit=agent_exit)
            result = triage.run("run", exit_code=1)
            assert f"{setting} exited with status {status}" in result.stderr
            assert json.loads(triage.report.read_text())["phase"] == "triage"
            assert not (triage.root / ".worktrees/task-1").exists()


def test_blank_source_output_starts_no_triage_session(triage: RunTriageRepo):
    """Blank `error_source` output starts no triage session, so idle runs cost no agent."""
    triage.setup_runner(output="  ")
    triage.run("add", "-s", "todo", "Work", "-d", "A task")
    triage.run("run")
    assert [call[1][0] for call in triage.calls_read()] == ["work"]


def test_triage_skipped_when_lock_held_or_ticket_named(triage: RunTriageRepo):
    """Triage is skipped while another run holds the triage lock or when `--ticket` is given, so
    errors are triaged once and named tickets start at once.
    """
    triage.setup_runner()
    triage.run("add", "-s", "todo", "Work", "-d", "A task")
    with triage_lock(triage.root) as acquired:
        assert acquired
        triage.run("run")
    assert not triage.source_calls.exists()
    triage.run("edit", "TASK-1", "-s", "todo")
    triage.run("run", "--ticket", "TASK-1")
    assert not triage.source_calls.exists()
    assert [call[1][0] for call in triage.calls_read()] == ["work", "work"]


def test_blank_triage_settings_are_rejected(triage: RunTriageRepo, subtests: pytest.Subtests):
    """Blank `error_source` or `triage_model` settings are refused when the config loads."""
    config = triage.root / "chitty.toml"
    original = config.read_text()
    for setting in ("error_source", "triage_model"):
        with subtests.test(setting=setting):
            config.write_text(
                original.replace("autocommit = false", f'autocommit = false\n{setting} = "  "')
            )
            with pytest.raises(ChittyError, match=setting):
                Repo.open(triage.root)


def test_preflight_refuses_source_without_prompt_command(triage: RunTriageRepo):
    """`error_source` with an agent command lacking `{prompt}` is refused before any worktree is
    made, since triage needs a prompt.
    """
    config = triage.root / "chitty.toml"
    config.write_text(
        config.read_text().replace(
            "autocommit = false", 'autocommit = true\nsetup = "true"\nerror_source = "errors"'
        )
    )
    for args in (
        ("init", "--quiet"),
        ("branch", "-M", "main"),
        ("config", "user.email", "test@example.com"),
        ("config", "user.name", "Test"),
        ("add", "--all"),
        ("commit", "--quiet", "-m", "setup"),
    ):
        subprocess.run(["git", *args], cwd=triage.root, check=True)
    result = triage.run("run", exit_code=1)
    assert "error_source" in result.stderr
    assert "{prompt}" in result.stderr
    assert not (triage.root / ".worktrees").exists()


def test_preflight_uses_selected_agent(triage: RunTriageRepo):
    """The `{prompt}` check uses the agent command chosen with `--agent`, not only the default."""
    from chitty.run import _preflight

    config = triage.root / "chitty.toml"
    config.write_text(
        config.read_text().replace(
            "autocommit = false",
            'autocommit = true\nsetup = "true"\nerror_source = "errors"',
        )
        + '\n[agent_commands]\ngood = "pi -p {prompt}"\nbad = "pi {id}"\n'
    )
    subprocess.run(["git", "init", "--quiet"], cwd=triage.root, check=True)
    repo = Repo.open(triage.root)
    _preflight(repo, "good")
    with pytest.raises(ChittyError, match=r"error_source.*\{prompt\}"):
        _preflight(repo, "bad")
