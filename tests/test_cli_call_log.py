import json
from datetime import UTC, datetime

import click
import pytest
from click.testing import CliRunner
from hypothesis import HealthCheck, given, settings
from hypothesis import strategies as st

from chitty.call_log import calls_path
from chitty.cli import cli as command
from tests.conftest import CliRepo
from tests.support import git


def records():
    path = calls_path(datetime.now(UTC))
    return [json.loads(line) for line in path.read_text().splitlines()] if path.exists() else []


def value_for(kind, filename):
    if isinstance(kind, click.types.Tuple):
        return [value for item in kind.types for value in value_for(item, filename)]
    if isinstance(kind, click.Choice):
        return [kind.choices[0]]
    if isinstance(kind, click.File):
        return [str(filename)]
    if isinstance(kind, click.types.IntParamType):
        return ["1"]
    return ["SENTINEL_PRIVATE_TEXT"]


@pytest.fixture
def existing_ticket(cli: CliRepo):
    git(cli.root, "init", "-q")
    git(cli.root, "config", "user.email", "test@example.com")
    git(cli.root, "config", "user.name", "Test")
    cli.run("init")
    cli.run("add", "-s", "todo", "Existing", "-d", "Description")
    return "TASK-1"


@given(st.data(), st.booleans())
@settings(suppress_health_check=[HealthCheck.function_scoped_fixture])
def test_options_logged_without_values(cli: CliRepo, existing_ticket, data, exists):
    filename = cli.tmp / "input"
    filename.write_text("SENTINEL_PRIVATE_TEXT")
    ticket = existing_ticket if exists else "TASK-999999"
    options = [p for p in command.commands["edit"].params if isinstance(p, click.Option)]
    selected = data.draw(st.lists(st.sampled_from(options), unique_by=lambda p: p.name))
    args = ["edit", ticket]
    expected = []
    for option in selected:
        args.append(data.draw(st.sampled_from(option.opts)))
        expected.append(max(option.opts + option.secondary_opts, key=len))
        if not option.is_flag:
            values = value_for(option.type, filename)
            args.extend(values * (option.nargs if len(values) == 1 else 1))
    CliRunner().invoke(command, args)
    record = records()[-1]
    assert record["options"] == sorted(expected)
    assert "SENTINEL_PRIVATE_TEXT" not in json.dumps(record)


def test_outcome_logged(cli: CliRepo, monkeypatch: pytest.MonkeyPatch, subtests):
    runner = CliRunner()
    rows = [
        (["list"], "list", 0, None),
        (["show", "TASK-999999"], "show", 1, "ChittyError"),
        (["edit", "TASK-1", "--status", "bad"], "edit", 2, "BadParameter"),
        (["not-a-command"], None, 2, "NoSuchCommand"),
        (["update"], "update", 2, "UsageError"),
        (["next"], "next", 3, "NoNextTicket"),
        (["edit", "--help"], "edit", 0, None),
    ]
    for args, name, code, error in rows:
        with subtests.test(args=args):
            before = len(records())
            result = runner.invoke(command, args)
            assert result.exit_code == code, result.output
            assert len(records()) == before + 1
            record = records()[-1]
            assert (record["command"], record["exit"], record["error"]) == (name, code, error)
    git(cli.root, "init", "-q")
    git(cli.root, "config", "user.email", "test@example.com")
    git(cli.root, "config", "user.name", "Test")
    cli.run("init")
    cli.run("add", "-s", "todo", "Existing", "-d", "Description")
    with subtests.test(args=["import", "backlog-md"]):
        before = len(records())
        result = runner.invoke(command, ["import", "backlog-md"])
        assert result.exit_code == 1
        assert "already contains tasks" in result.output
        assert len(records()) == before + 1
        record = records()[-1]
        assert (record["command"], record["exit"], record["error"]) == (
            "import backlog-md",
            1,
            "ChittyError",
        )
    with subtests.test(case="unexpected exception"), monkeypatch.context() as patch:
        patch.setattr("chitty.cli._repo", lambda: (_ for _ in ()).throw(KeyError("secret")))
        before = len(records())
        result = runner.invoke(command, ["list"])
        assert result.exit_code == 1
        assert len(records()) == before + 1
        record = records()[-1]
        assert (record["command"], record["exit"], record["error"]) == ("list", 1, "KeyError")
    with subtests.test(case="cold-read exit"), monkeypatch.context() as patch:
        patch.setattr("chitty.cli._repo", lambda: None)
        patch.setattr("chitty.cli.cold_read", lambda *args: 7)
        before = len(records())
        result = runner.invoke(command, ["cold-read", "TASK-1"])
        assert result.exit_code == 7
        assert len(records()) == before + 1
        record = records()[-1]
        assert (record["command"], record["exit"], record["error"]) == (
            "cold-read",
            7,
            "SystemExit",
        )
    for exception, code, error in [
        (SystemExit(None), 0, None),
        (SystemExit("private"), 1, "SystemExit"),
        (click.exceptions.Exit(5), 5, "Exit"),
        (KeyboardInterrupt(), 1, "KeyboardInterrupt"),
    ]:
        with subtests.test(exception=exception), monkeypatch.context() as patch:

            def fail(error=exception):
                raise error

            patch.setattr("chitty.cli._repo", fail)
            before = len(records())
            result = runner.invoke(command, ["list"])
            assert result.exit_code == code
            assert len(records()) == before + 1
            record = records()[-1]
            assert (record["command"], record["exit"], record["error"]) == ("list", code, error)
    before = len(records())
    assert runner.invoke(command, ["--version"]).exit_code == 0
    assert len(records()) == before


def test_land_records_call_after_removing_worktree(cli, monkeypatch):
    from tests.conftest import make_landing

    config = cli.root / "chitty.toml"
    config.write_text('project = "example-project"\n' + config.read_text())
    landing = make_landing(cli, "TASK")
    project = "example-project"
    landing.git("branch", "-m", "plan/example", cwd=landing.worktree)
    ticket = next((landing.worktree / "chitty/tasks").glob("TASK-1--*.md"))
    ticket.write_text(ticket.read_text().replace("Description.", "Plan change."))
    landing.git("add", "chitty/tasks", cwd=landing.worktree)
    landing.git("commit", "--quiet", "-m", "plan change", cwd=landing.worktree)
    before = len(records())
    monkeypatch.chdir(landing.worktree)
    try:
        result = CliRunner().invoke(command, ["land"])
    finally:
        monkeypatch.chdir(landing.root)
    assert result.exit_code == 0, result.output
    assert not landing.worktree.exists()
    assert "cannot write call log" not in result.output
    assert len(records()) == before + 1
    assert (records()[-1]["command"], records()[-1]["project"]) == ("land", project)
