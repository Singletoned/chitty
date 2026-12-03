import subprocess
import tempfile
from pathlib import Path
from typing import get_args

import pytest

from chitty.model import SECTION_ORDER, SectionName, TaskError, section_name

ROOT = Path(__file__).resolve().parents[1]


def check_literal(name: str) -> subprocess.CompletedProcess[str]:
    tmp = ROOT / "tmp"
    tmp.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=tmp) as directory:
        source = Path(directory) / "example.py"
        source.write_text(
            f'from chitty.model import parse\nparse("example").with_section({name!r}, "x")\n'
        )
        return subprocess.run(
            [str(ROOT / ".venv/bin/pyright"), str(source)],
            cwd=ROOT,
            text=True,
            capture_output=True,
            check=False,
        )


def test_bogus_literal_is_rejected() -> None:
    """Pyright rejects an unknown section name, so a typo fails type checking instead of at run
    time.
    """
    result = check_literal("Bogus")
    assert result.returncode != 0, result.stdout + result.stderr
    assert "Bogus" in result.stdout + result.stderr


def test_notes_literal_is_accepted() -> None:
    """Pyright accepts a real section name."""
    result = check_literal("Notes")
    assert result.returncode == 0, result.stdout + result.stderr


def test_section_name_validation(subtests) -> None:
    """`section_name` accepts only exact names, so a wrong case or stray space is an error."""
    for name in SECTION_ORDER:
        with subtests.test(name=name):
            assert section_name(name) == name
    for name in ("Bogus", "notes", "Notes "):
        with (
            subtests.test(name=name),
            pytest.raises(TaskError, match=f"^unknown section: {name}$"),
        ):
            section_name(name)


def test_literal_matches_section_order() -> None:
    """The `SectionName` type lists exactly the sections in `SECTION_ORDER`, so the two never drift
    apart.
    """
    assert set(get_args(SectionName)) == set(SECTION_ORDER)
