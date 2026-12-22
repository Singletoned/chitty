import json
import string
from pathlib import Path

import pytest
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
from tests.conftest import RepoDirs
from tests.support import CONFIG


@pytest.fixture
def custom_root(repo: RepoDirs, monkeypatch: pytest.MonkeyPatch) -> Path:
    """A repository configured with custom priorities, as the working directory."""
    config = CONFIG.replace(
        "[contexts.tasks]", 'priorities = ["now", "soon", "", "later"]\n\n[contexts.tasks]', 1
    )
    (repo.root / "chitty.toml").write_text(config)
    monkeypatch.chdir(repo.root)
    return repo.root


def test_default_priority_order(repo: RepoDirs, monkeypatch: pytest.MonkeyPatch) -> None:
    """By default, `list` orders tickets high, medium, unset, then low."""
    monkeypatch.chdir(repo.root)
    monkeypatch.setenv("CHITTY_ACTOR", "test-agent")
    runner = CliRunner()
    for priority in ("low", None, "medium", "high"):
        args = ["add", str(priority), "-d", "x"]
        if priority is not None:
            args.extend(("-p", priority))
        result = runner.invoke(cli, args, catch_exceptions=False)
        assert result.exit_code == 0, result.output
    result = runner.invoke(cli, ["list", "--json"], catch_exceptions=False)
    assert result.exit_code == 0, result.output
    assert [task["priority"] for task in json.loads(result.stdout)] == [
        "high",
        "medium",
        None,
        "low",
    ]


def test_write_configured_priorities(custom_root: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """`add` and `edit` accept only configured priorities and list the choices; an empty value
    clears the priority on `edit` only.
    """
    monkeypatch.setenv("CHITTY_ACTOR", "test-agent")
    message = "priority 'high' is not configured; choose from now, soon, later"
    result = CliRunner().invoke(cli, ["add", "T", "-d", "x", "-p", "high"])
    assert result.exit_code != 0
    assert message in result.output
    assert list((custom_root / "chitty").rglob("TASK-*.md")) == []
    result = CliRunner().invoke(cli, ["add", "T", "-d", "x", "-p", "now"])
    assert result.exit_code == 0, result.output
    path = next((custom_root / "chitty").rglob("TASK-*.md"))
    assert "priority: now" in path.read_text()
    result = CliRunner().invoke(cli, ["edit", "TASK-1", "-p", "later"])
    assert result.exit_code == 0, result.output
    before = path.read_bytes()
    result = CliRunner().invoke(cli, ["edit", "TASK-1", "-p", "high"])
    assert result.exit_code != 0
    assert message in result.output
    assert path.read_bytes() == before
    result = CliRunner().invoke(cli, ["edit", "TASK-1", "-p", ""])
    assert result.exit_code == 0, result.output
    assert "priority:" not in path.read_text()
    result = CliRunner().invoke(cli, ["add", "T", "-d", "x", "-p", ""])
    assert result.exit_code != 0
    assert "priority '' is not configured" in result.output


def test_check_unconfigured_priority(custom_root: Path) -> None:
    """`chitty check` reports a ticket whose priority is not configured, naming its file."""
    tasks = custom_root / "chitty" / "tasks"
    tasks.mkdir(parents=True)
    path = tasks / "TASK-1--ticket.md"
    path.write_text(
        "---\ntitle: Ticket\nstatus: todo\npriority: high\ncreated: 2026-01-01\n---\n"
        "\n## Description\n\nTest.\n"
    )
    result = CliRunner().invoke(cli, ["check"])
    assert result.exit_code != 0
    assert f"{path}: priority 'high' is not configured" in result.output


def test_mcp_configured_priorities(custom_root: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """MCP `add` accepts configured priorities and refuses others with the CLI's message."""
    from mcp.server.mcpserver.exceptions import ToolError

    from tests.test_mcp import call

    monkeypatch.setenv("CHITTY_ACTOR", "test-agent")
    task = call("add", status="todo", title="T", description="x", priority="now")
    assert task["priority"] == "now"
    with pytest.raises(
        ToolError, match="priority 'high' is not configured; choose from now, soon, later"
    ):
        call("add", status="todo", title="T", description="x", priority="high")


def test_empty_priority_is_rejected() -> None:
    """An empty `priority:` in a ticket file is a parse error, since a missing key already means no
    priority.
    """
    with pytest.raises(TaskError, match="priority must not be empty; remove the key instead"):
        parse('---\ntitle: Empty\nstatus: todo\npriority: ""\ncreated: 2026-01-01\n---\n')


def test_custom_priorities_list_and_next(custom_root: Path) -> None:
    """Custom priorities set the order in `list` and `next`, show no default glyphs, and rank
    unknown values last.
    """
    tasks = custom_root / "chitty" / "tasks"
    tasks.mkdir(parents=True)
    for number, priority in enumerate(("later", None, "soon", "now", "high"), 1):
        field = f"priority: {priority}\n" if priority else ""
        (tasks / f"TASK-{number}--ticket.md").write_text(
            f"---\ntitle: {priority}\nstatus: todo\n{field}created: 2026-01-0{number}\n---\n"
            "\n## Description\n\nTest.\n"
        )
    result = CliRunner().invoke(cli, ["list", "--json"], catch_exceptions=False)
    assert result.exit_code == 0, result.output
    assert [task["priority"] for task in json.loads(result.stdout)] == [
        "now",
        "soon",
        None,
        "later",
        "high",
    ]
    result = CliRunner().invoke(cli, ["list"], catch_exceptions=False)
    assert result.exit_code == 0, result.output
    now = next(line for line in result.output.splitlines() if "TASK-4" in line)
    high = next(line for line in result.output.splitlines() if "TASK-5" in line)
    for glyph in ("⏫", "➖", "⏬"):
        assert glyph not in now
    assert "⏫" not in high
    result = CliRunner().invoke(cli, ["next", "--mode", "work"], catch_exceptions=False)
    assert result.exit_code == 0, result.output
    assert result.stdout == "work TASK-4\n"


@settings(max_examples=examples(50))
@given(
    priorities=st.permutations(["high", "medium", "low", ""]),
    status=st.sampled_from(("todo", "doing", "review")),
    values=st.lists(st.sampled_from(("high", "medium", "low", None)), min_size=1, max_size=8),
)
def test_ordering(priorities, status, values) -> None:
    """`ordered` and `choose` rank tickets by the configured priority list, in whatever order it is
    given.
    """
    tasks = []
    facts = []
    for number, value in enumerate(values, 1):
        field = f"priority: {value}\n" if value is not None else ""
        task = parse(
            f"---\ntitle: Test\nstatus: {status}\n{field}created: 2026-01-01\n---\n"
            "\n## Description\n\nTest.\n"
        )
        tasks.append(StoredTask(TaskId("TASK", number), "tasks", Path(str(number)), False, task))
        facts.append(TicketFacts(f"TASK-{number}", "tasks", status, value, None, False, False))

    def rank(value):
        return priorities.index("" if value is None else value)

    result = ordered(tasks, statuses=(status,), priorities=priorities)
    assert result == sorted(tasks, key=lambda task: rank(task.task.frontmatter.priority))
    selected = choose(
        tuple(facts),
        priorities=priorities,
        held={f.id: frozenset() for f in facts},
        priority_of={f.id: f.priority for f in facts},
    )
    assert selected is not None
    assert selected is not None
    assert rank(selected.priority) == min(map(rank, values))


@settings(max_examples=examples(50))
@given(
    names=st.lists(st.text(min_size=1, max_size=10), unique=True, max_size=8),
    name=st.one_of(st.none(), st.text(max_size=10)),
    position=st.integers(min_value=0, max_value=8),
)
def test_rank(names, name, position) -> None:
    """`priority_rank` gives a name's position in the list, and unknown names rank after every
    listed one.
    """
    priorities = list(names)
    priorities.insert(position, "")
    value = "" if name is None else name
    expected = next((i for i, item in enumerate(priorities) if item == value), len(priorities))
    assert priority_rank(name, priorities) == expected


def config(**extra: object) -> RepoConfig:
    return RepoConfig.model_validate(
        {
            "format": 1,
            "default_context": "tasks",
            "autocommit": False,
            "contexts": {"tasks": {"prefix": "TASK"}},
            **extra,
        }
    )


def assert_refused(priorities: list[str], message: str) -> None:
    with pytest.raises(ValidationError) as caught:
        config(priorities=priorities)
    assert message in str(caught.value)


def test_default() -> None:
    """The default priorities are high, medium, unset and low, with their glyphs."""
    assert config().priorities == ["⏫high", "➖medium", "", "⏬low"]


def test_missing_empty() -> None:
    """A priority list without `""` is refused, since tickets with no priority need a place in the
    order.
    """
    assert_refused(
        ["high"], 'priorities must contain "" exactly once, to place tickets with no priority'
    )


def test_repeated_empty() -> None:
    """A priority list with `""` twice is refused, so tickets with no priority have exactly one
    rank.
    """
    assert_refused(
        ["", ""], 'priorities must contain "" exactly once, to place tickets with no priority'
    )


def test_duplicate_name() -> None:
    """A priority list naming one priority twice is refused, so each priority has one rank."""
    assert_refused(["a", "a", ""], "priorities lists 'a' twice")


def test_surrounding_whitespace() -> None:
    """A priority name with surrounding spaces is refused, so names match what people type."""
    assert_refused(
        [" a", ""],
        "priority ' a' must be one word or phrase on one line, without surrounding spaces",
    )


@settings(max_examples=examples(50))
@given(
    name=st.text(alphabet=string.ascii_letters, min_size=1, max_size=5),
    boundary=st.sampled_from("\n\r\x0b\x0c\x1c\x1d\x1e\x85\u2028\u2029"),
    data=st.data(),
)
def test_line_break(name: str, boundary: str, data: st.DataObject) -> None:
    """A priority name containing any Unicode line break is refused, so it fits on one line of a
    ticket.
    """
    position = data.draw(st.integers(min_value=0, max_value=len(name)))
    name = name[:position] + boundary + name[position:]
    assert_refused(
        [name, ""],
        f"priority {name!r} must be one word or phrase on one line, without surrounding spaces",
    )
