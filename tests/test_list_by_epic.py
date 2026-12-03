from pathlib import Path
from unittest.mock import patch

from hypothesis import given
from hypothesis import strategies as st

from chitty.ids import TaskId
from chitty.model import parse
from chitty.store import StoredTask, epic_groups
from tests.conftest import CliRepo


def ticket(number: int, label: str | None) -> StoredTask:
    labels = f"labels: ['epic:{label}']\n" if label is not None else ""
    task = parse(
        f"---\ntitle: Test {number}\nstatus: todo\ncreated: 2026-01-01\n"
        f"{labels}---\n\n## Description\n\nTest.\n"
    )
    return StoredTask(TaskId("TASK", number), "tasks", Path(str(number)), False, task)


@given(
    st.lists(
        st.one_of(
            st.none(),
            st.sampled_from(["TASK-1", "TASK-2", "TASK-3", "TASK-99", "TASK-100", "some-name"]),
        ),
        min_size=1,
        max_size=3,
    )
)
def test_epic_groups_keep_every_ticket_once(values):
    tasks = [ticket(i, value) for i, value in enumerate(values, 1)]
    extra = ticket(99, None)
    active = {str(t.id): t for t in [*tasks, extra]}
    groups = epic_groups(tasks, active)
    assert {value for value, _, _ in groups if value is not None} == set(values) - {None}
    heads = [head for _, head, _ in groups if head and head in tasks]
    members = [member for _, _, group in groups for member in group]
    assert sorted(str(t.id) for t in heads + members) == sorted(str(t.id) for t in tasks)
    assert not {str(t.id) for t in heads} & {str(t.id) for t in members}
    for _, _, group in groups:
        assert group == [t for t in tasks if t in group]
    no_epic = [group for value, _, group in groups if value is None]
    assert no_epic == (
        [[t for t, v in zip(tasks, values, strict=True) if v is None and t not in heads]]
        if any(v is None and t not in heads for t, v in zip(tasks, values, strict=True))
        else []
    )
    if no_epic:
        assert groups[-1][0] is None


def test_list_by_epic_shows_heads_and_members(cli: CliRepo):
    cli.run("add", "Parent", "-s", "backlog", "-d", "x")
    cli.run("add", "First", "-s", "todo", "-d", "x", "-l", "epic:TASK-1")
    cli.run("add", "Second", "-s", "todo", "-d", "x", "-l", "epic:TASK-1")
    cli.run("add", "Named", "-s", "todo", "-d", "x", "-l", "epic:some-name")
    cli.run("add", "Alone", "-s", "todo", "-d", "x")
    lines = cli.run("list", "--by-epic").stdout.splitlines()
    assert lines[0].startswith("TASK-1") and "Parent" in lines[0]
    assert lines[1].startswith("  TASK-2") and lines[2].startswith("  TASK-3")
    assert lines[3] == "epic:some-name" and lines[4].startswith("  TASK-4")
    assert lines[5] == "no epic" and lines[6].startswith("  TASK-5")
    with patch("chitty.cli._terminal_columns", return_value=None):
        lines = cli.run("list", "--by-epic").stdout.splitlines()
    assert lines[0] == "## TASK-1 Parent [backlog] (2)"
    assert lines[1].startswith("TASK-2 First") and lines[2].startswith("TASK-3 Second")
    assert lines[3] == "## epic:some-name (1)" and lines[4].startswith("TASK-4 Named")
    assert lines[5] == "## no epic (1)" and lines[6].startswith("TASK-5 Alone")


def test_list_by_epic_refuses_json_and_blockers(cli: CliRepo):
    for option in ("--json", "--blockers"):
        result = cli.run("list", "--by-epic", option, exit_code=2)
        assert "--by-epic" in result.output and option in result.output
