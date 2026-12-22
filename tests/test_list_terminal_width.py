from unittest.mock import patch

from chitty.cli import _columns, _list_width
from tests.conftest import CliRepo


def test_list_width(cli: CliRepo):
    """List width is the configured width capped at the terminal width, or just the setting when
    output is not a terminal.
    """
    assert _list_width(100, None) == 100
    assert _list_width(100, 60) == 60
    assert _list_width(100, 200) == 100


def test_list_fits_terminal(cli: CliRepo):
    """Long titles are cut with `…` to fit the terminal, so list lines never wrap."""
    cli.run("add", "-s", "todo", "x" * 90, "-d", "x")
    with patch("chitty.cli._terminal_columns", return_value=60, create=True):
        line = cli.run("list").stdout.splitlines()[0]
    assert _columns(line) <= 60
    assert line.endswith("…")
