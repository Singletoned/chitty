import json
import string
import unicodedata
from collections import Counter
from unittest.mock import patch

import pytest
from hypothesis import given
from hypothesis import strategies as st

from chitty.config import RepoConfig, split_priority
from chitty.model import EPIC_GLYPH, LABEL_GLYPHS, STATUS_GLYPHS, label_summary
from chitty.selection import (
    BLOCKER_GLYPH,
    BROKEN_DEPENDENCY_GLYPH,
    DEPENDENCY_GLYPH,
    HELD_GLYPH,
    HUMAN_GLYPH,
    RUNNING_GLYPH,
)
from tests.conftest import CliRepo


def test_glyphs_are_single_wide_characters(subtests: pytest.Subtests):
    """Every list glyph is one double-width character with no variation selector,
    so `chitty list` columns line up in any terminal.
    """
    for glyph in (
        *STATUS_GLYPHS.values(),
        *(split_priority(entry)[0] for entry in RepoConfig.model_fields["priorities"].default),
        BLOCKER_GLYPH,
        BROKEN_DEPENDENCY_GLYPH,
        DEPENDENCY_GLYPH,
        HELD_GLYPH,
        HUMAN_GLYPH,
        RUNNING_GLYPH,
        *LABEL_GLYPHS.values(),
        EPIC_GLYPH,
    ):
        if glyph:
            with subtests.test(glyph=glyph):
                assert len(glyph) == 1
                assert "\ufe0f" not in glyph
                assert unicodedata.east_asian_width(glyph) == "W"


@given(
    st.lists(
        st.one_of(
            st.sampled_from(list(LABEL_GLYPHS)),
            st.text(alphabet=string.ascii_letters + string.digits + "-", min_size=1).map(
                lambda value: "epic:" + value
            ),
            st.text(alphabet=string.ascii_letters + string.digits + "-", min_size=1).filter(
                lambda value: value not in LABEL_GLYPHS
            ),
        ),
        unique=True,
    ),
    st.booleans(),
)
def test_label_summary(labels, open_questions):
    """`label_summary` shows known labels as glyphs, any epics as one 🧩 and other
    labels sorted as short forms.
    """
    glyphs = "".join(
        glyph
        for label, glyph in LABEL_GLYPHS.items()
        if label in labels or (label == "question" and open_questions)
    )
    if any(label.startswith("epic:") for label in labels):
        glyphs += EPIC_GLYPH
    other = sorted(
        label for label in labels if label not in LABEL_GLYPHS and not label.startswith("epic:")
    )
    expected = " ".join(filter(None, (glyphs, " ".join("+" + label for label in other))))
    result = label_summary(labels, open_questions=open_questions)
    assert result == expected
    assert result.count("❓") == int("question" in labels or open_questions)


def test_list_shows_label_glyphs(cli: CliRepo):
    """`chitty list` ends each line with the label summary, while JSON keeps the full
    labels.
    """
    labels = ["bug", "epic:TASK-1", "epic:TASK-2", "cli"]
    args = [arg for label in labels for arg in ("-l", label)]
    cli.run("add", "-s", "todo", "Labelled ticket", "-d", "x", *args)
    with patch("chitty.cli._terminal_columns", return_value=80):
        line = cli.run("list").stdout.splitlines()[0]
    assert line.endswith("🐞🧩 +cli")
    items = json.loads(cli.run("list", "--json").stdout)
    assert Counter(items[0]["labels"]) == Counter(labels)


def terminal_width(text):
    width = 0
    for char in text:
        if char == "\ufe0f" or unicodedata.combining(char):
            continue
        width += 2 if unicodedata.east_asian_width(char) in ("W", "F") else 1
    return width


def test_priority_and_unset_titles_align(cli: CliRepo):
    """Titles start in the same column whether or not a ticket has a priority."""
    cli.run("add", "-s", "todo", "High title", "-d", "x", "-p", "high")
    cli.run("add", "-s", "todo", "Unset title", "-d", "x")
    lines = cli.run("list").stdout.splitlines()
    offsets = [
        terminal_width(line[: line.index(title)])
        for line, title in zip(lines, ("High title", "Unset title"))
    ]
    assert offsets[0] == offsets[1]
