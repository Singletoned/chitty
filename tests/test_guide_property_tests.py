import re
from pathlib import Path

import pytest
from click.testing import CliRunner

from chitty.cli import cli

ROOT = Path(__file__).parents[1]
ROLES = ROOT / "src" / "chitty" / "roles"


def _flat(text: str) -> str:
    return " ".join(text.split())


def run_guide(*args: str) -> str:
    result = CliRunner().invoke(cli, ["guide", *args], catch_exceptions=False)
    assert result.exit_code == 0, result.output
    return result.stdout


@pytest.mark.parametrize("role", ["plan", "cold-read"])
def test_guide_expands_property_signals(role: str):
    """The plan and cold-read guides include the shared property signals in place of the marker,
    so both roles get the same advice from one file.
    """
    signals = (ROLES / "property-signals.md").read_text().rstrip()
    output = run_guide(role)
    assert "<!-- property-signals -->" not in output
    assert _flat(signals) in _flat(output)


def test_role_guides_name_no_language_or_test_tool(subtests: pytest.Subtests):
    """No role guide names a language or test tool, since guides serve repositories in any
    language.
    """
    for path in ROLES.glob("*.md"):
        with subtests.test(role=path.name):
            assert (
                re.search(
                    r"python|pytest|unittest|quickcheck|fast-check|jest",
                    path.read_text(),
                    re.IGNORECASE,
                )
                is None
            )
