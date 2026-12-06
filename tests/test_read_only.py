import asyncio
from pathlib import Path

import pytest
from click.testing import CliRunner
from mcp.server.mcpserver.exceptions import ToolError

from chitty.cli import cli as command
from chitty.mcp import create_server
from chitty.store import READ_COMMANDS
from tests.conftest import CliRepo
from tests.support import call, git


@pytest.fixture
def prepared(cli: CliRepo) -> tuple[CliRepo, str]:
    git(cli.root, "init", "-q")
    git(cli.root, "config", "user.email", "test@example.com")
    git(cli.root, "config", "user.name", "Test")
    cli.run("init")
    cli.run("add", "Existing", "-d", "Description")
    git(cli.root, "add", ".")
    git(cli.root, "commit", "-qm", "setup")
    suggestion = cli.run("suggest", str(cli.root), "Waiting").output.split()[0]
    return cli, suggestion


def snapshot(cli: CliRepo) -> tuple[str, str, dict[str, bytes]]:
    data = cli.tmp / "data"
    return (
        git(cli.root, "status", "--porcelain"),
        git(cli.root, "rev-parse", "HEAD"),
        {
            str(p.relative_to(data)): p.read_bytes()
            for p in data.rglob("*")
            if p.is_file() and not p.is_relative_to(data / "chitty" / "calls")
        },
    )


TOOLS = {tool.name for tool in asyncio.run(create_server(Path.cwd()).list_tools())}
TOOL_ARGS = {
    "suggest": {"project": "repo"},
    "add": {"title": "Example"},
    "edit": {"id": "TASK-1"},
    "note": {"id": "TASK-1", "text": "Example"},
    "move": {"id": "TASK-1", "context": "tasks"},
    "renumber": {"path": "TASK-1"},
}


class TestReadOnlyCli:
    @pytest.mark.parametrize("name", sorted(set(command.commands) - READ_COMMANDS))
    def test_write_commands_refuse(self, prepared, monkeypatch, name):
        cli, _ = prepared
        before = snapshot(cli)
        monkeypatch.setenv("CHITTY_READ_ONLY", "1")
        result = CliRunner().invoke(command, [name], catch_exceptions=False)
        assert result.exit_code != 0
        assert f"chitty {name} refused: CHITTY_READ_ONLY is set" in result.output
        assert snapshot(cli) == before

    @pytest.mark.parametrize("args", [("--pull",), ("--dismiss", "x", "--id", "ID")])
    def test_inbox_writes_refuse(self, prepared, monkeypatch, args):
        cli, suggestion = prepared
        before = snapshot(cli)
        monkeypatch.setenv("CHITTY_READ_ONLY", "1")
        result = CliRunner().invoke(
            command,
            ["inbox", *(suggestion if x == "ID" else x for x in args)],
            catch_exceptions=False,
        )
        assert result.exit_code != 0
        assert "refused: CHITTY_READ_ONLY is set" in result.output
        assert snapshot(cli) == before

    @pytest.mark.parametrize(
        "args",
        [
            ("--help",),
            ("show", "TASK-1"),
            ("list",),
            ("next",),
            ("guide",),
            ("path",),
            ("whoami",),
            ("check",),
            ("summary",),
            ("inbox",),
            ("pull",),
        ],
    )
    def test_read_commands_change_nothing(self, prepared, monkeypatch, args):
        cli, _ = prepared
        baseline = CliRunner().invoke(command, args, catch_exceptions=False)
        before = snapshot(cli)
        monkeypatch.setenv("CHITTY_READ_ONLY", "1")
        result = CliRunner().invoke(command, args, catch_exceptions=False)
        assert result.exit_code == baseline.exit_code
        assert snapshot(cli) == before

    @pytest.mark.parametrize("value", ["yes", ""])
    @pytest.mark.parametrize("args", [("add", "example"), ("show", "TASK-1")])
    def test_bad_value_refused(self, prepared, monkeypatch, value, args):
        cli, _ = prepared
        before = snapshot(cli)
        monkeypatch.setenv("CHITTY_READ_ONLY", value)
        result = CliRunner().invoke(command, args, catch_exceptions=False)
        assert result.exit_code != 0
        assert "CHITTY_READ_ONLY must be 1 or unset" in result.output
        assert snapshot(cli) == before


class TestReadOnlyMcp:
    @pytest.mark.parametrize("name", sorted(TOOLS - READ_COMMANDS))
    def test_write_tools_refuse(self, prepared, monkeypatch, name):
        cli, _ = prepared
        before = snapshot(cli)
        monkeypatch.setenv("CHITTY_READ_ONLY", "1")
        with pytest.raises(ToolError, match="refused: CHITTY_READ_ONLY is set"):
            call(name, **TOOL_ARGS.get(name, {}))
        assert snapshot(cli) == before

    @pytest.mark.parametrize("kwargs", [{"pull": True}, {"dismiss": "reason", "ids": ["ID"]}])
    def test_inbox_writes_refuse(self, prepared, monkeypatch, kwargs):
        cli, suggestion = prepared
        if "ids" in kwargs:
            kwargs = {**kwargs, "ids": [suggestion]}
        before = snapshot(cli)
        monkeypatch.setenv("CHITTY_READ_ONLY", "1")
        with pytest.raises(ToolError, match="refused: CHITTY_READ_ONLY is set"):
            call("inbox", **kwargs)
        assert snapshot(cli) == before
