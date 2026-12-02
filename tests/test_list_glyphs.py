import json
import string
import unicodedata
import unittest
from collections import Counter
from unittest.mock import patch

from hypothesis import given
from hypothesis import strategies as st

from chitty.config import RepoConfig, split_priority
from chitty.model import EPIC_GLYPH, LABEL_GLYPHS, STATUS_GLYPHS, label_summary
from chitty.selection import (
    BLOCKER_GLYPH,
    BROKEN_DEPENDENCY_GLYPH,
    DEPENDENCY_GLYPH,
    HUMAN_GLYPH,
    RUNNING_GLYPH,
)
from tests.test_cli import CliTestCase


class TestListGlyphs(unittest.TestCase):
    def test_glyphs_are_single_wide_characters(self):
        for glyph in (
            *STATUS_GLYPHS.values(),
            *(split_priority(entry)[0] for entry in RepoConfig.model_fields["priorities"].default),
            BLOCKER_GLYPH,
            BROKEN_DEPENDENCY_GLYPH,
            DEPENDENCY_GLYPH,
            HUMAN_GLYPH,
            RUNNING_GLYPH,
            *LABEL_GLYPHS.values(),
            EPIC_GLYPH,
        ):
            if glyph:
                with self.subTest(glyph=glyph):
                    assert len(glyph) == 1
                    assert "\ufe0f" not in glyph
                    assert unicodedata.east_asian_width(glyph) == "W"


class TestLabelSummary(unittest.TestCase):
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
        )
    )
    def test_label_summary(self, labels):
        glyphs = "".join(glyph for label, glyph in LABEL_GLYPHS.items() if label in labels)
        if any(label.startswith("epic:") for label in labels):
            glyphs += EPIC_GLYPH
        other = sorted(
            label for label in labels if label not in LABEL_GLYPHS and not label.startswith("epic:")
        )
        expected = " ".join(filter(None, (glyphs, f"[{','.join(other)}]" if other else "")))
        assert label_summary(labels) == expected


class TestListAlignment(CliTestCase):
    def test_list_shows_label_glyphs(self):
        labels = ["bug", "epic:TASK-1", "epic:TASK-2", "cli"]
        args = [arg for label in labels for arg in ("-l", label)]
        self.run_cli("add", "Labelled ticket", "-d", "x", *args)
        with patch("chitty.cli._terminal_columns", return_value=80):
            line = self.run_cli("list").stdout.splitlines()[0]
        assert line.endswith("🐞🧩 [cli]")
        items = json.loads(self.run_cli("list", "--json").stdout)
        assert Counter(items[0]["labels"]) == Counter(labels)

    @staticmethod
    def terminal_width(text):
        width = 0
        for char in text:
            if char == "\ufe0f" or unicodedata.combining(char):
                continue
            width += 2 if unicodedata.east_asian_width(char) in ("W", "F") else 1
        return width

    def test_priority_and_unset_titles_align(self):
        self.run_cli("add", "High title", "-d", "x", "-p", "high")
        self.run_cli("add", "Unset title", "-d", "x")
        lines = self.run_cli("list").stdout.splitlines()
        offsets = [
            self.terminal_width(line[: line.index(title)])
            for line, title in zip(lines, ("High title", "Unset title"))
        ]
        assert offsets[0] == offsets[1]
