import asyncio
from pathlib import Path

import click
from click.testing import CliRunner

from chitty.cli import cli
from chitty.mcp import create_server


def test_help_and_tool_descriptions_do_not_mention_contexts():
    runner = CliRunner()

    def check_help(command: click.Command, path: list[str]) -> None:
        result = runner.invoke(cli, [*path, "--help"], catch_exceptions=False)
        assert result.exit_code == 0, result.output
        assert "context" not in result.output.lower(), path
        if isinstance(command, click.Group):
            ctx = click.Context(command)
            for name in command.list_commands(ctx):
                child = command.get_command(ctx, name)
                assert child is not None
                check_help(child, [*path, name])

    check_help(cli, [])
    for tool in asyncio.run(create_server(Path.cwd()).list_tools()):
        assert "context" not in (tool.description or "").lower(), tool.name
