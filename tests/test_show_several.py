import json
from pathlib import Path
from tempfile import TemporaryDirectory

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from tests import examples
from tests.conftest import CliRepo, make_cli, make_repo


@settings(max_examples=examples(30), deadline=None)
@given(
    titles=st.lists(
        st.text(alphabet="abcdefghijklmnopqrstuvwxyz", min_size=1, max_size=12),
        min_size=1,
        max_size=4,
        unique=True,
    ),
    choices=st.lists(st.integers(min_value=0, max_value=100), min_size=2, max_size=5),
    history=st.booleans(),
)
def test_several_match_single(titles, choices, history):
    with TemporaryDirectory() as directory, pytest.MonkeyPatch.context() as monkeypatch:
        cli = make_cli(make_repo(Path(directory), monkeypatch), monkeypatch)
        for title in titles:
            cli.run("add", "-s", "todo", title, "-d", "Description")
        ids = [f"TASK-{choice % len(titles) + 1}" for choice in choices]
        options = ["--history"] if history else []
        singles = [cli.run("show", task_id, *options).stdout for task_id in ids]
        assert cli.run("show", *ids, *options).stdout == "\n".join(singles)
        objects = [
            json.loads(cli.run("show", task_id, *options, "--json").stdout) for task_id in ids
        ]
        assert json.loads(cli.run("show", *ids, *options, "--json").stdout) == objects


@pytest.mark.parametrize("options", [(), ("--json",)])
def test_unknown_id_prints_nothing(cli: CliRepo, options):
    cli.run("add", "-s", "todo", "Known", "-d", "Description")
    result = cli.run("show", "TASK-1", "TASK-99999", *options, exit_code=1)
    assert result.stdout == ""
    assert "TASK-99999" in result.stderr


def test_multiple_sections(cli: CliRepo):
    cli.run("add", "-s", "todo", "First", "-d", "First description")
    cli.run("add", "-s", "todo", "Second", "-d", "Second description")
    assert cli.run("show", "TASK-1", "TASK-2", "--section", "description").stdout == (
        "First description\n\nSecond description\n"
    )
