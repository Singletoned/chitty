import asyncio
from pathlib import Path

import pytest

from chitty.mcp import create_server
from tests.conftest import CliRepo


@pytest.mark.parametrize(
    "args",
    [
        ("list", "-c", "tasks"),
        ("check", "-c", "tasks"),
        ("fix", "-c", "tasks"),
        ("import", "backlog-md", "--context", "tasks"),
    ],
)
def test_commands_have_no_context_option(cli: CliRepo, args: tuple[str, ...]):
    result = cli.run(*args, exit_code=2)
    assert "No such option" in result.stderr


def test_tools_have_no_context_parameter(cli: CliRepo):
    tools = asyncio.run(create_server(Path.cwd()).list_tools())
    selected = {tool.name: tool for tool in tools if tool.name in {"list", "check", "fix"}}
    assert set(selected) == {"list", "check", "fix"}
    for tool in selected.values():
        assert "context" not in tool.input_schema["properties"]
