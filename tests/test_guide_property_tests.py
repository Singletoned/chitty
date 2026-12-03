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


def test_property_signals_are_shared_and_guides_are_language_agnostic(
    subtests: pytest.Subtests,
):
    """Property signals live in one shared file included by the plan and cold-read guides, and no
    role guide names a language or test tool, since guides serve every repo.
    """
    role_files = list(ROLES.glob("*.md"))
    contents = {path.name: path.read_text() for path in role_files}
    sources = [name for name, text in contents.items() if "These signal a property" in text]
    assert sources == ["property-signals.md"]
    assert "<!-- property-signals -->" in contents["plan.md"].splitlines()
    assert "<!-- property-signals -->" in contents["cold-read.md"].splitlines()
    for name, text in contents.items():
        with subtests.test(role=name):
            assert (
                re.search(r"python|pytest|unittest|quickcheck|fast-check|jest", text, re.IGNORECASE)
                is None
            )
