import asyncio

from chitty.mcp import create_server
from tests.conftest import CliRepo


class TestNoMove:
    def test_cli_has_no_move(self, cli: CliRepo):
        result = cli.run("move", "TASK-1", "tasks", exit_code=2)
        assert "No such command" in result.output

    def test_mcp_has_no_move(self, cli: CliRepo):
        tools = asyncio.run(create_server(cli.root).list_tools())
        assert "move" not in {tool.name for tool in tools}
