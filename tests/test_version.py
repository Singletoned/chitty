from unittest.mock import patch

from click.testing import CliRunner

from chitty.cli import cli
from chitty.config import CHITTY_VERSION


def test_runtime_version_comes_from_the_source_package():
    """`CHITTY_VERSION` is the package `__version__`, so the config version matches the code."""
    from chitty import __version__

    assert CHITTY_VERSION == __version__


@patch("importlib.metadata.version", return_value="0.0.0")
def test_cli_version_uses_running_code_version(_version: object) -> None:
    """`chitty --version` reports the running code's version, not installed metadata,
    so editable installs report the truth.
    """
    result = CliRunner().invoke(cli, ["--version"], catch_exceptions=False)

    assert result.exit_code == 0, result.output
    assert result.output == f"chitty, version {CHITTY_VERSION}\n"
