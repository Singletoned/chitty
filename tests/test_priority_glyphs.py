import json
import string
from unittest.mock import patch

import pytest
from click.testing import CliRunner
from hypothesis import given
from hypothesis import strategies as st
from pydantic import ValidationError

from chitty.cli import cli
from chitty.config import ContextConfig, RepoConfig, split_priority
from tests.conftest import RepoDirs
from tests.support import CONFIG


def test_examples(subtests) -> None:
    """`split_priority` separates a leading emoji glyph, including modifiers and joined sequences,
    from the name, and keeps plain punctuation in the name.
    """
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
        with subtests.test(entry=entry):
            assert split_priority(entry) == expected


@given(
    st.lists(st.sampled_from(["⏫", "🔥", "👍🏽", "🏳️‍🌈", "⬆️"]), max_size=3),
    st.text(alphabet=string.ascii_lowercase + "^`-", min_size=1),
    st.booleans(),
)
def test_round_trip(glyphs: list[str], name: str, space: bool) -> None:
    """`split_priority` recovers any glyph and name joined with or without one space."""
    glyph = "".join(glyphs)
    separator = " " if glyph and space else ""
    assert split_priority(glyph + separator + name) == (glyph, name)


def test_validation_and_properties(subtests) -> None:
    """Priority config refuses glyph-only, badly spaced or duplicate names, and exposes names and
    glyphs separately.
    """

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
        with subtests.test(values=values):
            with pytest.raises(ValidationError) as raised:
                config(values)
            assert message in str(raised.value)
    result = config(["🔥now", "", "later"])
    assert result.priority_names == ["now", "", "later"]
    assert result.priority_glyphs == {"now": "🔥", "": "", "later": ""}


def test_list_shows_configured_glyphs(repo: RepoDirs, monkeypatch: pytest.MonkeyPatch) -> None:
    """`chitty list` shows each ticket's configured glyph, and none for unglyphed or unknown
    priorities.
    """
    (repo.root / "chitty.toml").write_text(
        CONFIG.replace(
            "[contexts.tasks]",
            'priorities = ["🔥now", "⬆️soon", "", "later"]\n\n[contexts.tasks]',
            1,
        )
    )
    monkeypatch.chdir(repo.root)
    monkeypatch.setenv("CHITTY_ACTOR", "test-agent")
    runner = CliRunner()
    for priority in ("now", "soon", "later", None):
        args = ["add", str(priority), "-d", "x"]
        if priority is not None:
            args.extend(("-p", priority))
        result = runner.invoke(cli, args, catch_exceptions=False)
        assert result.exit_code == 0, result.output
    tasks = repo.root / "chitty" / "tasks"
    (tasks / "TASK-5--high.md").write_text(
        "---\ntitle: high\nstatus: todo\npriority: high\ncreated: 2026-01-01\n---\n"
        "\n## Description\n\nTest.\n"
    )
    with patch("chitty.cli._terminal_columns", return_value=100):
        result = runner.invoke(cli, ["list"], catch_exceptions=False)
    assert result.exit_code == 0, result.output
    lines = {
        number: next(line for line in result.output.splitlines() if f"TASK-{number} " in line)
        for number in range(1, 6)
    }
    assert "🔥" in lines[1]
    assert "⬆️" in lines[2]
    for number in (3, 4, 5):
        for glyph in ("🔥", "⬆️", "⏫", "➖", "⏬"):
            assert glyph not in lines[number]


def test_add_and_list(repo: RepoDirs, monkeypatch: pytest.MonkeyPatch) -> None:
    """Priorities configured with glyphs are set and listed by their bare names, and `check` accepts
    them.
    """
    (repo.root / "chitty.toml").write_text(
        CONFIG.replace(
            "[contexts.tasks]", 'priorities = ["🔥now", "", "later"]\n\n[contexts.tasks]', 1
        )
    )
    monkeypatch.chdir(repo.root)
    monkeypatch.setenv("CHITTY_ACTOR", "test-agent")
    runner = CliRunner()
    for priority in ("later", "now"):
        result = runner.invoke(cli, ["add", priority, "-d", "x", "-p", priority])
        assert result.exit_code == 0, result.output
    result = runner.invoke(cli, ["list", "--json"])
    assert result.exit_code == 0, result.output
    assert [task["priority"] for task in json.loads(result.stdout)] == ["now", "later"]
    result = runner.invoke(cli, ["check"])
    assert result.exit_code == 0, result.output
