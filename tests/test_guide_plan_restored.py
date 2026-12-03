import re
from importlib.resources import files
from pathlib import Path

import pytest

from chitty.store import ROLE_NAMES, guide

TICKET_ID = re.compile(r"TASK-[0-9]")


def _flat(text: str) -> str:
    return " ".join(text.split())


def test_no_guide_names_a_ticket(subtests: pytest.Subtests):
    """No guide names a local ticket ID, since guides reach other repos where those IDs mean
    nothing.
    """
    texts = {role: guide(role, directory=Path.cwd(), workflow="runner") for role in ROLE_NAMES}
    for path in files("chitty").iterdir():
        if path.name.startswith("guide") and path.name.endswith(".md"):
            texts[path.name] = path.read_text()
    for name, text in texts.items():
        with subtests.test(guide=name):
            # A generic foreign-project citation is an example, not a local ticket.
            assert TICKET_ID.search(text.replace("`other TASK-4`", "")) is None
