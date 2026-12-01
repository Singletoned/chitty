import json
import os
import string
import unittest
from unittest.mock import patch

from click.testing import CliRunner
from hypothesis import given
from hypothesis import strategies as st
from pydantic import ValidationError

from chitty.cli import cli
from chitty.config import ContextConfig, RepoConfig, split_priority
from tests.support import CONFIG, RepoTestCase


class SplitPriorityTests(unittest.TestCase):
    def test_examples(self) -> None:
        for entry, expected in [
            ("⏫high", ("⏫", "high")),
            ("high", ("", "high")),
            ("🔥 urgent", ("🔥", "urgent")),
            ("👍🏽ok", ("👍🏽", "ok")),
            ("🏳️‍🌈pride", ("🏳️‍🌈", "pride")),
            ("🔥⬆️x", ("🔥⬆️", "x")),
            ("-1", ("", "-1")),
            ("^urgent", ("", "^urgent")),
        ]:
            with self.subTest(entry=entry):
                self.assertEqual(split_priority(entry), expected)

    @given(
        st.lists(st.sampled_from(["⏫", "🔥", "👍🏽", "🏳️‍🌈", "⬆️"]), max_size=3),
        st.text(alphabet=string.ascii_lowercase + "^`-", min_size=1),
        st.booleans(),
    )
    def test_round_trip(self, glyphs: list[str], name: str, space: bool) -> None:
        glyph = "".join(glyphs)
        separator = " " if glyph and space else ""
        self.assertEqual(split_priority(glyph + separator + name), (glyph, name))

    def test_validation_and_properties(self) -> None:
        def config(priorities: list[str]) -> RepoConfig:
            return RepoConfig(
                format=1,
                default_context="tasks",
                autocommit=False,
                workflow="tickets",
                review=False,
                contexts={"tasks": ContextConfig(prefix="TASK")},
                priorities=priorities,
            )

        for values, message in [
            (["⬆️", ""], "priority '⬆️' has a glyph but no name"),
            ([" 🔥x", ""], "without surrounding spaces"),
            (["🔥  x", ""], "without surrounding spaces"),
            (["🔥x", "x", ""], "priorities lists 'x' twice"),
        ]:
            with self.subTest(values=values):
                with self.assertRaises(ValidationError) as raised:
                    config(values)
                self.assertIn(message, str(raised.exception))
        result = config(["🔥now", "", "later"])
        self.assertEqual(result.priority_names, ["now", "", "later"])
        self.assertEqual(result.priority_glyphs, {"now": "🔥", "": "", "later": ""})


class GlyphPriorityCliTests(RepoTestCase):
    def test_list_shows_configured_glyphs(self) -> None:
        (self.root / "chitty.toml").write_text(
            CONFIG.replace(
                "[contexts.tasks]",
                'priorities = ["🔥now", "⬆️soon", "", "later"]\n\n[contexts.tasks]',
                1,
            )
        )
        previous = os.getcwd()
        os.chdir(self.root)
        self.addCleanup(os.chdir, previous)
        self.enterContext(patch.dict(os.environ, {"CHITTY_ACTOR": "test-agent"}))
        runner = CliRunner()
        for priority in ("now", "soon", "later", None):
            args = ["add", str(priority), "-d", "x"]
            if priority is not None:
                args.extend(("-p", priority))
            result = runner.invoke(cli, args, catch_exceptions=False)
            self.assertEqual(result.exit_code, 0, result.output)
        tasks = self.root / "chitty" / "tasks"
        (tasks / "TASK-5--high.md").write_text(
            "---\ntitle: high\nstatus: todo\npriority: high\ncreated: 2026-01-01\n---\n"
            "\n## Description\n\nTest.\n"
        )
        with patch("chitty.cli._terminal_columns", return_value=100):
            result = runner.invoke(cli, ["list"], catch_exceptions=False)
        self.assertEqual(result.exit_code, 0, result.output)
        lines = {
            number: next(line for line in result.output.splitlines() if f"TASK-{number} " in line)
            for number in range(1, 6)
        }
        self.assertIn("🔥", lines[1])
        self.assertIn("⬆️", lines[2])
        for number in (3, 4, 5):
            for glyph in ("🔥", "⬆️", "⏫", "➖", "⏬"):
                self.assertNotIn(glyph, lines[number])

    def test_add_and_list(self) -> None:
        (self.root / "chitty.toml").write_text(
            CONFIG.replace(
                "[contexts.tasks]", 'priorities = ["🔥now", "", "later"]\n\n[contexts.tasks]', 1
            )
        )
        previous = os.getcwd()
        os.chdir(self.root)
        self.addCleanup(os.chdir, previous)
        self.enterContext(patch.dict(os.environ, {"CHITTY_ACTOR": "test-agent"}))
        runner = CliRunner()
        for priority in ("later", "now"):
            result = runner.invoke(cli, ["add", priority, "-d", "x", "-p", priority])
            self.assertEqual(result.exit_code, 0, result.output)
        result = runner.invoke(cli, ["list", "--json"])
        self.assertEqual(result.exit_code, 0, result.output)
        self.assertEqual([task["priority"] for task in json.loads(result.stdout)], ["now", "later"])
        result = runner.invoke(cli, ["check"])
        self.assertEqual(result.exit_code, 0, result.output)
