import shutil
import string
from datetime import date

import pytest
from click.testing import CliRunner
from hypothesis import HealthCheck, given, settings
from hypothesis import strategies as st
from mcp.server.mcpserver.exceptions import ToolError

from chitty.cli import cli, plain_list
from chitty.model import TaskError, parse, render_scalar
from chitty.store import Repo
from tests import examples
from tests.conftest import CliRepo, RepoDirs
from tests.support import call

TEXT = (
    "---\ntitle: Test\nstatus: todo\ncreated: 2026-11-23\n"
    "moved_from: HUMAN-3\n---\n\n## Description\n\nTest.\n"
)
DUE = "due: 2026-12-01\n"
WITH_DUE = TEXT.replace("moved_from:", DUE + "moved_from:")


def test_parse_render_json():
    """A `due` date parses to a `date`, renders back unchanged and shows in JSON as ISO text."""
    task = parse(WITH_DUE)
    assert task.frontmatter.due == date(2026, 12, 1)
    assert task.render() == WITH_DUE
    assert task.as_dict()["due"] == "2026-12-01"


def test_missing():
    """A ticket without `due` has no due date, so the field is optional."""
    task = parse(TEXT)
    assert task.frontmatter.due is None
    assert task.as_dict()["due"] is None


def test_with_field():
    """`due` can be set from a date or ISO string and cleared, giving back the original text either
    way.
    """
    task = parse(TEXT)
    for value in (date(2026, 12, 1), "2026-12-01"):
        updated = task.with_field("due", value)
        assert updated.render() == WITH_DUE
        assert updated.with_field("due", None).render() == TEXT


def test_malformed(subtests):
    """A non-ISO or impossible `due` fails with a message naming the field and the problem."""
    for value, message in (
        ("01-12-2026", "'01-12-2026' is not an ISO 8601 date (YYYY-MM-DD)"),
        (
            "2026-13-01",
            (
                "Input should be a valid date or datetime, "
                "month value is outside expected range of 1-12"
            ),
        ),
    ):
        with subtests.test(value=value), pytest.raises(TaskError) as error:
            parse(TEXT.replace("moved_from:", f"due: {value}\nmoved_from:"))
        assert str(error.value) == f"due: {message}"


@settings(max_examples=examples(50))
@given(st.dates())
def test_dates(value):
    """Any date round-trips through `due` unchanged, so no date is mangled on save."""
    text = parse(TEXT).with_field("due", value).render()
    task = parse(text)
    assert task.frontmatter.due == value
    assert task.render() == text


@settings(max_examples=examples(50))
@given(st.text(alphabet=string.printable[:95]))
def test_strings(value):
    """Any bad `due` text fails with a `due:` error, never a crash or another field's error."""
    text = TEXT.replace("moved_from:", f"due: {render_scalar(value)}\nmoved_from:")
    try:
        parse(text)
    except TaskError as error:
        assert str(error).startswith("due: "), str(error)


def test_check(repo: RepoDirs, monkeypatch: pytest.MonkeyPatch):
    """`chitty check` reports a malformed `due` with the file path, so hand edits are caught."""
    directory = repo.root / "chitty" / "tasks"
    directory.mkdir(parents=True)
    path = directory / "TASK-1--t.md"
    path.write_text(TEXT.replace("moved_from:", "due: 01-12-2026\nmoved_from:"))
    monkeypatch.chdir(repo.root)
    result = CliRunner().invoke(cli, ["check"])
    assert result.exit_code != 0
    assert f"{path}: due: '01-12-2026' is not an ISO 8601 date (YYYY-MM-DD)" in result.output


def write_tickets(cli: CliRepo, dates: list[date | None]):
    directory = cli.root / "chitty/tasks"
    shutil.rmtree(directory, ignore_errors=True)
    directory.mkdir(parents=True)
    for number, due in enumerate(dates, 1):
        text = TEXT.replace("title: Test", f"title: Ticket {number}")
        if due is not None:
            text = text.replace("moved_from:", f"due: {due}\nmoved_from:")
        (directory / f"TASK-{number}--ticket-{number}.md").write_text(text)


DATES = st.dates(min_value=date(2000, 1, 1), max_value=date(2099, 12, 31))


@settings(
    max_examples=examples(50),
    suppress_health_check=[HealthCheck.function_scoped_fixture],
    deadline=None,
)
@given(DATES, DATES)
def test_add_and_edit_set_due(cli: CliRepo, first: date, second: date):
    cli_id = cli.json("add", "-s", "todo", "CLI due", "-d", "Test", "--due", str(first))["id"]
    mcp_id = call("add", status="todo", title="MCP due", description="Test", due=str(first))["id"]
    for ident in (cli_id, mcp_id):
        assert cli.json("show", ident)["due"] == str(first)
    cli.run("edit", cli_id, "--due", str(second))
    call("edit", id=mcp_id, due=str(second))
    for ident in (cli_id, mcp_id):
        assert cli.json("show", ident)["due"] == str(second)
    cli.run("edit", cli_id, "--due", "")
    call("edit", id=mcp_id, due="")
    for ident in (cli_id, mcp_id):
        path = next((cli.root / "chitty/tasks").glob(f"{ident}--*.md"))
        assert not any(line.startswith("due:") for line in path.read_text().splitlines())


def test_malformed_due_is_refused(cli: CliRepo):
    ident = cli.json("add", "-s", "todo", "Existing", "-d", "Test")["id"]
    directory = cli.root / "chitty/tasks"
    path = next(directory.glob(f"{ident}--*.md"))
    for value in ("01-12-2026", "2026-02-30", ""):
        before = set(directory.glob("*.md"))
        result = cli.run("add", "-s", "todo", "Invalid", "-d", "Test", "--due", value, exit_code=1)
        assert result.output.startswith("Error: due: ")
        with pytest.raises(ToolError, match=r"^Error executing tool add: due: "):
            call("add", status="todo", title="Invalid", description="Test", due=value)
        assert set(directory.glob("*.md")) == before
        if value:
            original = path.read_bytes()
            result = cli.run("edit", ident, "--due", value, exit_code=1)
            assert result.output.startswith("Error: due: ")
            with pytest.raises(ToolError, match=r"^Error executing tool edit: due: "):
                call("edit", id=ident, due=value)
            assert path.read_bytes() == original


class TestDueList:
    @settings(
        max_examples=examples(50),
        suppress_health_check=[HealthCheck.function_scoped_fixture],
        deadline=None,
    )
    @given(st.lists(st.one_of(st.none(), DATES), max_size=20), DATES)
    def test_due_before_keeps_exactly_earlier_due(self, cli: CliRepo, dates, cutoff):
        """`--due-before` in the CLI and MCP lists exactly the tickets due before the cutoff, so
        undated and later tickets never appear.
        """
        write_tickets(cli, dates)
        expected = {
            f"TASK-{i}" for i, due in enumerate(dates, 1) if due is not None and due < cutoff
        }
        assert {t["id"] for t in cli.json("list", "--all", "--due-before", str(cutoff))} == expected
        assert {t["id"] for t in call("list", all=True, due_before=str(cutoff))} == expected

    def test_plain_list_shows_due_and_overdue(self, cli: CliRepo):
        """The plain list marks past due dates `overdue` and shows others as `due`, so late work
        stands out.
        """
        today = date(2026, 12, 1)
        write_tickets(cli, [date(2026, 11, 30), today, date(2026, 12, 2), None])
        repo = Repo.open(cli.root)
        tickets = list(repo.tasks(repo.context("tasks"), "active"))
        output = plain_list(tickets, [None] * 4, [None] * 4, today)
        assert "TASK-1 Ticket 1 | overdue: 2026-11-30" in output
        assert "TASK-2 Ticket 2 | due: 2026-12-01" in output
        assert "TASK-3 Ticket 3 | due: 2026-12-02" in output
        assert "TASK-4 Ticket 4\n" in output + "\n"

    def test_terminal_list_shows_due_and_overdue(self, cli: CliRepo):
        """The terminal list shows `overdue` or `due` beside dated tickets and nothing for undated
        ones.
        """
        write_tickets(cli, [date(2000, 1, 1), date(2099, 1, 1), None])
        lines = cli.run("list").stdout.splitlines()
        assert any("Ticket 1  overdue 2000-01-01" in line for line in lines)
        assert any("Ticket 2  due 2099-01-01" in line for line in lines)
        assert any("Ticket 3" in line and "due" not in line for line in lines)

    def test_due_before_refuses_malformed_date(self, cli: CliRepo):
        """`--due-before` refuses a non-ISO date in the CLI and MCP, naming the value, rather than
        guessing.
        """
        for value in ("01-12-2026", "20261201", "2026-1-1"):
            result = cli.run("list", "--due-before", value, exit_code=2)
            assert value in result.output
            with pytest.raises(ToolError, match=value):
                call("list", due_before=value)

    def test_terminal_due_reserves_width(self, cli: CliRepo, monkeypatch: pytest.MonkeyPatch):
        """A long title is cut so the due date still fits the terminal width."""
        write_tickets(cli, [date(2099, 1, 1)])
        path = next((cli.root / "chitty/tasks").glob("*.md"))
        path.write_text(path.read_text().replace("title: Ticket 1", "title: " + "Long " * 30))
        monkeypatch.setattr("chitty.cli._terminal_columns", lambda: 60)
        line = cli.run("list").stdout.strip()
        assert len(line) <= 60
        assert line.endswith("  due 2099-01-01")
