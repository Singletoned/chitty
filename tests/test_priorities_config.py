import json
import os
import string
import unittest
from pathlib import Path
from unittest.mock import patch

from click.testing import CliRunner
from hypothesis import given, settings
from hypothesis import strategies as st
from pydantic import ValidationError

from chitty.cli import cli
from chitty.config import RepoConfig
from chitty.ids import TaskId
from chitty.model import TaskError, parse
from chitty.selection import TicketFacts, choose, priority_rank
from chitty.store import StoredTask, ordered
from tests import examples
from tests.support import CONFIG, RepoTestCase


class PriorityOrderingCliTests(RepoTestCase):
    def test_default_priority_order(self) -> None:
        previous = os.getcwd()
        os.chdir(self.root)
        self.addCleanup(os.chdir, previous)
        self.enterContext(patch.dict(os.environ, {"CHITTY_ACTOR": "test-agent"}))
        runner = CliRunner()
        for priority in ("low", None, "medium", "high"):
            args = ["add", str(priority), "-d", "x"]
            if priority is not None:
                args.extend(("-p", priority))
            result = runner.invoke(cli, args, catch_exceptions=False)
            self.assertEqual(result.exit_code, 0, result.output)
        result = runner.invoke(cli, ["list", "--json"], catch_exceptions=False)
        self.assertEqual(result.exit_code, 0, result.output)
        self.assertEqual(
            [task["priority"] for task in json.loads(result.stdout)],
            ["high", "medium", None, "low"],
        )


class CustomPriorityTests(RepoTestCase):
    def setUp(self):
        super().setUp()
        config = CONFIG.replace(
            "[contexts.tasks]", 'priorities = ["now", "soon", "", "later"]\n\n[contexts.tasks]', 1
        )
        (self.root / "chitty.toml").write_text(config)
        previous = os.getcwd()
        os.chdir(self.root)
        self.addCleanup(os.chdir, previous)
        self.runner = CliRunner()

    def test_write_configured_priorities(self) -> None:
        self.enterContext(patch.dict(os.environ, {"CHITTY_ACTOR": "test-agent"}))
        message = "priority 'high' is not configured; choose from now, soon, later"
        result = self.runner.invoke(cli, ["add", "T", "-d", "x", "-p", "high"])
        self.assertNotEqual(result.exit_code, 0)
        self.assertIn(message, result.output)
        self.assertEqual(list((self.root / "chitty").rglob("TASK-*.md")), [])
        result = self.runner.invoke(cli, ["add", "T", "-d", "x", "-p", "now"])
        self.assertEqual(result.exit_code, 0, result.output)
        path = next((self.root / "chitty").rglob("TASK-*.md"))
        self.assertIn("priority: now", path.read_text())
        result = self.runner.invoke(cli, ["edit", "TASK-1", "-p", "later"])
        self.assertEqual(result.exit_code, 0, result.output)
        before = path.read_bytes()
        result = self.runner.invoke(cli, ["edit", "TASK-1", "-p", "high"])
        self.assertNotEqual(result.exit_code, 0)
        self.assertIn(message, result.output)
        self.assertEqual(path.read_bytes(), before)
        result = self.runner.invoke(cli, ["edit", "TASK-1", "-p", ""])
        self.assertEqual(result.exit_code, 0, result.output)
        self.assertNotIn("priority:", path.read_text())
        result = self.runner.invoke(cli, ["add", "T", "-d", "x", "-p", ""])
        self.assertNotEqual(result.exit_code, 0)
        self.assertIn("priority '' is not configured", result.output)

    def test_check_unconfigured_priority(self) -> None:
        tasks = self.root / "chitty" / "tasks"
        tasks.mkdir(parents=True)
        path = tasks / "TASK-1--ticket.md"
        path.write_text(
            "---\ntitle: Ticket\nstatus: todo\npriority: high\ncreated: 2026-01-01\n---\n"
            "\n## Description\n\nTest.\n"
        )
        result = self.runner.invoke(cli, ["check"])
        self.assertNotEqual(result.exit_code, 0)
        self.assertIn(f"{path}: priority 'high' is not configured", result.output)

    def test_mcp_configured_priorities(self) -> None:
        from mcp.server.mcpserver.exceptions import ToolError

        from tests.test_mcp import call

        self.enterContext(patch.dict(os.environ, {"CHITTY_ACTOR": "test-agent"}))
        task = call("add", title="T", description="x", priority="now")
        self.assertEqual(task["priority"], "now")
        with self.assertRaisesRegex(
            ToolError, "priority 'high' is not configured; choose from now, soon, later"
        ):
            call("add", title="T", description="x", priority="high")

    def test_empty_priority_is_rejected(self) -> None:
        with self.assertRaisesRegex(
            TaskError, "priority must not be empty; remove the key instead"
        ):
            parse('---\ntitle: Empty\nstatus: todo\npriority: ""\ncreated: 2026-01-01\n---\n')

    def test_custom_priorities_list_and_next(self) -> None:
        tasks = self.root / "chitty" / "tasks"
        tasks.mkdir(parents=True)
        for number, priority in enumerate(("later", None, "soon", "now", "high"), 1):
            field = f"priority: {priority}\n" if priority else ""
            (tasks / f"TASK-{number}--ticket.md").write_text(
                f"---\ntitle: {priority}\nstatus: todo\n{field}created: 2026-01-0{number}\n---\n"
                "\n## Description\n\nTest.\n"
            )
        result = self.runner.invoke(cli, ["list", "--json"], catch_exceptions=False)
        self.assertEqual(result.exit_code, 0, result.output)
        self.assertEqual(
            [task["priority"] for task in json.loads(result.stdout)],
            ["now", "soon", None, "later", "high"],
        )
        result = self.runner.invoke(cli, ["list"], catch_exceptions=False)
        self.assertEqual(result.exit_code, 0, result.output)
        now = next(line for line in result.output.splitlines() if "TASK-4" in line)
        high = next(line for line in result.output.splitlines() if "TASK-5" in line)
        for glyph in ("⏫", "➖", "⏬"):
            self.assertNotIn(glyph, now)
        self.assertNotIn("⏫", high)
        result = self.runner.invoke(cli, ["next", "--mode", "work"], catch_exceptions=False)
        self.assertEqual(result.exit_code, 0, result.output)
        self.assertEqual(result.stdout, "work TASK-4\n")


class PriorityOrderingProperties(unittest.TestCase):
    @settings(max_examples=examples(50))
    @given(
        priorities=st.permutations(["high", "medium", "low", ""]),
        status=st.sampled_from(("todo", "doing", "review")),
        values=st.lists(st.sampled_from(("high", "medium", "low", None)), min_size=1, max_size=8),
    )
    def test_ordering(self, priorities, status, values) -> None:
        tasks = []
        facts = []
        for number, value in enumerate(values, 1):
            field = f"priority: {value}\n" if value is not None else ""
            task = parse(
                f"---\ntitle: Test\nstatus: {status}\n{field}created: 2026-01-01\n---\n"
                "\n## Description\n\nTest.\n"
            )
            tasks.append(
                StoredTask(TaskId("TASK", number), "tasks", Path(str(number)), False, task)
            )
            facts.append(TicketFacts(f"TASK-{number}", "tasks", status, value, None, False, False))

        def rank(value):
            return priorities.index("" if value is None else value)

        result = ordered(tasks, statuses=(status,), priorities=priorities)
        self.assertEqual(
            result, sorted(tasks, key=lambda task: rank(task.task.frontmatter.priority))
        )
        selected = choose(
            tuple(facts),
            priorities=priorities,
            held={f.id: frozenset() for f in facts},
            priority_of={f.id: f.priority for f in facts},
        )
        self.assertIsNotNone(selected)
        assert selected is not None
        self.assertEqual(rank(selected.priority), min(map(rank, values)))

    @settings(max_examples=examples(50))
    @given(
        names=st.lists(st.text(min_size=1, max_size=10), unique=True, max_size=8),
        name=st.one_of(st.none(), st.text(max_size=10)),
        position=st.integers(min_value=0, max_value=8),
    )
    def test_rank(self, names, name, position) -> None:
        priorities = list(names)
        priorities.insert(position, "")
        value = "" if name is None else name
        expected = next((i for i, item in enumerate(priorities) if item == value), len(priorities))
        self.assertEqual(priority_rank(name, priorities), expected)


class PrioritiesConfigTests(unittest.TestCase):
    def config(self, **extra: object) -> RepoConfig:
        return RepoConfig.model_validate(
            {
                "format": 1,
                "default_context": "tasks",
                "autocommit": False,
                "contexts": {"tasks": {"prefix": "TASK"}},
                **extra,
            }
        )

    def assert_refused(self, priorities: list[str], message: str) -> None:
        with self.assertRaises(ValidationError) as caught:
            self.config(priorities=priorities)
        self.assertIn(message, str(caught.exception))

    def test_default(self) -> None:
        self.assertEqual(self.config().priorities, ["⏫high", "➖medium", "", "⏬low"])

    def test_missing_empty(self) -> None:
        self.assert_refused(
            ["high"], 'priorities must contain "" exactly once, to place tickets with no priority'
        )

    def test_repeated_empty(self) -> None:
        self.assert_refused(
            ["", ""], 'priorities must contain "" exactly once, to place tickets with no priority'
        )

    def test_duplicate_name(self) -> None:
        self.assert_refused(["a", "a", ""], "priorities lists 'a' twice")

    def test_surrounding_whitespace(self) -> None:
        self.assert_refused(
            [" a", ""],
            "priority ' a' must be one word or phrase on one line, without surrounding spaces",
        )

    @settings(max_examples=examples(50))
    @given(
        name=st.text(alphabet=string.ascii_letters, min_size=1, max_size=5),
        boundary=st.sampled_from("\n\r\x0b\x0c\x1c\x1d\x1e\x85\u2028\u2029"),
        data=st.data(),
    )
    def test_line_break(self, name: str, boundary: str, data: st.DataObject) -> None:
        position = data.draw(st.integers(min_value=0, max_value=len(name)))
        name = name[:position] + boundary + name[position:]
        self.assert_refused(
            [name, ""],
            f"priority {name!r} must be one word or phrase on one line, without surrounding spaces",
        )
