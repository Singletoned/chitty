import asyncio
import json
from contextlib import nullcontext
from datetime import UTC, datetime
from pathlib import Path
from unittest import mock

import pytest
from hypothesis import HealthCheck, given, settings
from hypothesis import strategies as st
from mcp.server.mcpserver.exceptions import ToolError

from chitty.call_log import calls_path
from chitty.mcp import create_server
from tests.conftest import CliRepo
from tests.support import call


def records():
    path = calls_path(datetime.now(UTC))
    return [json.loads(line) for line in path.read_text().splitlines()]


@given(data=st.data())
@settings(suppress_health_check=[HealthCheck.function_scoped_fixture])
def test_options_logged_without_values(cli: CliRepo, data):
    server = create_server(Path.cwd())
    tools = asyncio.run(server.list_tools())
    tool = next(tool for tool in tools if tool.name == "edit")
    names = list(tool.input_schema["properties"])
    selected = data.draw(st.sets(st.sampled_from(names)))
    extras = data.draw(st.sets(st.from_regex(r"extra_[a-z]{1,12}", fullmatch=True)))
    arguments = {name: "declared-value-sentinel" for name in selected}
    arguments.update({name: "undeclared-value-sentinel" for name in extras})
    try:
        asyncio.run(server.call_tool("edit", arguments))
    except ToolError:
        pass
    line = calls_path(datetime.now(UTC)).read_text().splitlines()[-1]
    assert json.loads(line)["options"] == sorted(selected)
    assert "declared-value-sentinel" not in line
    assert "undeclared-value-sentinel" not in line


@pytest.mark.parametrize(
    ("name", "arguments", "error", "patch"),
    [
        ("whoami", {}, None, False),
        ("show", {"id": "999999"}, "ChittyError", False),
        ("show", {}, "ValidationError", False),
        ("not-a-tool", {}, "ToolError", False),
        ("show", {"id": "1"}, "KeyError", True),
    ],
)
def test_outcome_logged(cli: CliRepo, name, arguments, error, patch):
    context = (
        mock.patch("chitty.mcp._repo", side_effect=KeyError("sentinel")) if patch else nullcontext()
    )
    with context:
        if error:
            with pytest.raises(ToolError):
                call(name, **arguments)
        else:
            assert call(name, **arguments) == "test-agent"
    entries = records()
    assert len(entries) == 1
    entry = entries[0]
    assert entry["front_end"] == "mcp"
    assert entry["exit"] is None
    assert entry["command"] == (None if name == "not-a-tool" else name)
    assert entry["error"] == error


def test_mcp_records_project_from_call_start(cli, monkeypatch, capsys):
    from mcp.server.mcpserver.server import MCPServer

    config = cli.root / "chitty.toml"
    config.write_text('project = "example-project"\n' + config.read_text())
    project = "example-project"
    directory = cli.root / "temporary-cwd"
    directory.mkdir()
    server = create_server(cli.root)

    async def remove_cwd(*args, **kwargs):
        directory.rmdir()

    monkeypatch.setattr(MCPServer, "call_tool", remove_cwd)
    monkeypatch.chdir(directory)
    try:
        asyncio.run(server.call_tool("whoami", {}))
    finally:
        monkeypatch.chdir(cli.root)
    assert "cannot write call log" not in capsys.readouterr().err
    assert records()[-1]["project"] == project
