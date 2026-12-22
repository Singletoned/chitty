from datetime import UTC, date, datetime

import pytest
from hypothesis import given
from hypothesis import strategies as st
from mcp.server.mcpserver.exceptions import ToolError

from chitty.errors import ChittyError
from chitty.model import new_task
from chitty.store import Edit, check_edit
from tests.conftest import CliRepo
from tests.test_mcp import call

SOURCE = st.sampled_from(("doing", "review"))
TEXT = st.text(alphabet="abc xyzé中", min_size=1, max_size=30).filter(
    lambda text: bool(text.strip())
)


def task_for_return(source, criteria, owner):
    return new_task(
        "Return ticket",
        date(2026, 1, 1),
        "Original description.",
        criteria,
        {"status": source, **({"owner": owner} if owner else {})},
    ).with_note("Existing note.")


def return_note(count):
    return "Review failed (design): missing contract; planning must choose it.\n" + "\n".join(
        f"{index}: fail - missing contract" for index in range(1, count + 1)
    )


@given(SOURCE, st.text(), st.text())
def test_direct_return_to_planning_is_refused(source, note, reviewer):
    """Work in `doing` or `review` cannot jump straight to `planning`; it must go through `to-plan`
    so a planner picks it up.
    """
    task = task_for_return(source, [], None)
    with pytest.raises(ChittyError, match="to-plan"):
        check_edit(task, Edit(status="planning", note=note), reviewer)


def test_mixed_old_and_new_returns_escalate():
    """A second return to planning, counting old `planning` returns, blocks the ticket for a human
    instead of looping.
    """
    task = task_for_return("doing", [], None)
    when = datetime(2026, 1, 1, tzinfo=UTC)
    task = task.with_history(when, "other", "doing", "planning")
    task = task.with_history(when, "other", "doing", "to-plan")
    result = check_edit(task, Edit(status="to-plan", note="Needs a decision"), "reviewer")
    assert (result.status, result.owner) == ("blocked", "human")


@given(
    SOURCE,
    st.lists(TEXT, max_size=4),
    st.one_of(st.none(), TEXT),
    st.sampled_from((None, "", " ", "\n\t")),
    st.booleans(),
)
def test_blank_reason_is_refused_before_mutation(source, criteria, owner, reason, repeated):
    """Returning to `to-plan` needs a non-blank note and leaves the ticket unchanged when refused,
    so planners always learn why.
    """
    task = task_for_return(source, criteria, owner)
    original = task.render()
    edit = (
        Edit(status="to-plan", notes=(() if reason is None else (reason,)))
        if repeated
        else Edit(status="to-plan", note=reason)
    )
    with pytest.raises(ChittyError, match="to-plan requires --note"):
        check_edit(task, edit, "fresh-reviewer")
    assert task.render() == original


@given(SOURCE, st.lists(TEXT, max_size=4), st.one_of(st.none(), TEXT), TEXT, st.booleans())
def test_return_releases_owner_and_preserves_unrelated_content(
    source, criteria, owner, reason, repeated
):
    """Returning to `to-plan` clears the owner and keeps the description, criteria and notes, so
    planning starts from the full record.
    """
    task = task_for_return(source, criteria, owner)
    original = task.render()
    note = reason.strip() + "\n" + return_note(len(criteria))
    edit = Edit(status="to-plan", notes=(note,)) if repeated else Edit(status="to-plan", note=note)
    result = check_edit(task, edit, "fresh-reviewer").apply(
        task, datetime.now(UTC), "fresh-reviewer"
    )
    assert result.frontmatter.status == "to-plan"
    assert result.frontmatter.owner is None
    assert result.criteria == task.criteria
    assert "Original description." in result.render()
    assert "Existing note." in result.render()
    assert note in result.render()
    assert task.render() == original


@given(st.integers(min_value=1, max_value=5), st.sampled_from(("missing", "pass", "duplicate")))
def test_review_return_requires_complete_failing_verdict(count, invalid):
    """A reviewer returning to `to-plan` must fail every criterion exactly once, so the verdict is
    complete and unambiguous.
    """
    task = task_for_return("review", ["Criterion"] * count, None)
    note = return_note(count)
    if invalid == "missing":
        note = return_note(count - 1)
    elif invalid == "pass":
        note = note.replace(": fail -", ": pass -")
    else:
        note += "\n1: fail - duplicated"
    with pytest.raises(ChittyError):
        check_edit(task, Edit(status="to-plan", note=note), "fresh-reviewer")


def test_reviewer_must_be_independent_but_worker_can_return_own_work():
    """A worker may return its own `doing` ticket to planning but may not review it, so reviews stay
    independent.
    """
    task = task_for_return("doing", [], "worker").with_history(
        datetime(2026, 1, 1, tzinfo=UTC), "worker", "todo", "doing"
    )
    edit = Edit(status="to-plan", note="Missing contract; planning must choose it.")
    assert check_edit(task, edit, "worker").status == "to-plan"
    task = task.with_field("status", "review").with_history(
        datetime(2026, 1, 1, tzinfo=UTC), "worker", "doing", "review"
    )
    with pytest.raises(ChittyError, match="cannot review this task"):
        check_edit(task, edit, "worker")


def test_cli_and_mcp_returns_preserve_work_and_expose_planning(
    cli: CliRepo, subtests: pytest.Subtests, monkeypatch: pytest.MonkeyPatch
):
    """Through CLI or MCP, a return to `to-plan` needs a note, keeps the worker's files and shows up
    for planners, not in `chitty next`.
    """
    for source in ("doing", "review"):
        for interface in ("cli", "mcp"):
            with subtests.test(source=source, interface=interface):
                monkeypatch.setenv("CHITTY_ACTOR", "worker")
                ticket = cli.json(
                    "add", "-s", "todo", "Return me", "-d", "Original", "--ac", "Contract"
                )["id"]
                cli.run("edit", ticket, "-s", "doing", "--owner", "worker")
                if source == "review":
                    cli.run("edit", ticket, "-s", "review")
                    monkeypatch.setenv("CHITTY_ACTOR", "reviewer")
                artifact = cli.root / f"{ticket}.txt"
                artifact.write_text("Partial implementation\n")
                path = cli.json("show", ticket)["path"]
                before = cli.root.joinpath(path).read_text()
                if interface == "cli":
                    cli.run("edit", ticket, "-s", "to-plan", exit_code=1)
                    assert cli.root.joinpath(path).read_text() == before
                    cli.run("edit", ticket, "-s", "to-plan", "--note", return_note(1))
                else:
                    with pytest.raises(ToolError):
                        call("edit", id=ticket, status="to-plan")
                    assert cli.root.joinpath(path).read_text() == before
                    call("edit", id=ticket, status="to-plan", note=return_note(1))
                task = cli.json("show", ticket)
                assert task["status"] == "to-plan"
                assert task["owner"] is None
                text = cli.root.joinpath(task["path"]).read_text()
                assert f"{source} → to-plan" in text
                assert "missing contract" in text
                assert artifact.read_text() == "Partial implementation\n"
                assert ticket in cli.run("list", "-s", "to-plan").stdout
    cli.run("next", exit_code=3)
    assert not (cli.root / ".worktrees").exists()


def test_invalid_review_verdict_does_not_write(cli: CliRepo, monkeypatch: pytest.MonkeyPatch):
    """A review verdict without per-criterion lines is refused by both CLI and MCP with no change to
    the ticket.
    """
    cli.run("add", "-s", "todo", "Return me", "-d", "Original", "--ac", "Contract")
    cli.run("edit", "1", "-s", "review")
    monkeypatch.setenv("CHITTY_ACTOR", "reviewer")
    path = cli.root.joinpath(cli.json("show", "1")["path"])
    before = path.read_text()
    note = "Review failed (design): missing contract"
    cli.run("edit", "1", "-s", "to-plan", "--note", note, exit_code=1)
    assert path.read_text() == before
    with pytest.raises(ToolError):
        call("edit", id="TASK-1", status="to-plan", note=note)
    assert path.read_text() == before
