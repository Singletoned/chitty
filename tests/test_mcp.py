import ast
import asyncio
import os
import subprocess
from pathlib import Path
from typing import get_args
from unittest import mock

import pytest
from mcp.server.mcpserver.exceptions import ToolError

from chitty.mcp import Status, create_server
from chitty.model import STATUSES
from chitty.store import repository_guide
from tests.conftest import CliRepo
from tests.support import call, ticket_file


def test_inbox_lists_named_project_and_refuses_pull_with_project(
    cli: CliRepo, monkeypatch: pytest.MonkeyPatch
):
    """MCP lists named inboxes outside a repository; pulling needs a repository."""
    call("suggest", project="external", title="Waiting", create=True)
    monkeypatch.chdir(cli.tmp)
    assert call("inbox", project="external")[0]["title"] == "Waiting"
    with pytest.raises(ToolError):
        call("inbox", project="external", pull=True)


def test_inbox_adopts_ownerless_project(cli: CliRepo):
    cli.run("init")
    call("suggest", project="external", title="First", create=True)
    second = call("suggest", project="external", title="Second").split("  ")[0]
    result = call("inbox", project="external", pull=True, ids=[second])
    assert len(result["task_ids"]) == 1
    remaining = call("inbox", project="external")[0]["id"]
    assert call("inbox", project="external", ids=[remaining], dismiss="reason") == [remaining]


def test_inbox_dismiss(cli: CliRepo):
    cli.run("init")
    ids = [
        call("suggest", project=cli.root.name, title=title).split("  ")[0]
        for title in ("First", "Second", "Third")
    ]
    for kwargs in (
        {"dismiss": "reason"},
        {"dismiss": "reason", "ids": [ids[0]], "pull": True},
    ):
        with pytest.raises(ToolError):
            call("inbox", **kwargs)
    assert len(call("inbox")) == 3
    before = set((cli.root / "chitty").rglob("*.md"))
    assert call("inbox", project=cli.root.name, ids=ids[:1], dismiss="reason") == ids[:1]
    assert call("inbox", ids=ids[1:2], dismiss="reason") == ids[1:2]
    assert [item["id"] for item in call("inbox")] == ids[2:]
    assert set((cli.root / "chitty").rglob("*.md")) == before


def test_inbox_pull_with_ids(cli: CliRepo):
    """MCP `inbox` refuses `ids` without `pull` and pulls only the named suggestions, so agents can
    take one suggestion at a time.
    """
    cli.run("init")
    first = call("suggest", project=cli.root.name, title="First").split("  ")[0]
    second = call("suggest", project=cli.root.name, title="Second").split("  ")[0]
    with pytest.raises(ToolError):
        call("inbox", ids=[second])
    assert call("inbox", pull=True, ids=[first]) == {"task_ids": ["TASK-1"], "skipped": {}}
    assert [item["id"] for item in call("inbox")] == [second]


def test_suggest_withdraw(cli: CliRepo):
    """MCP `suggest` with `withdraw` refuses any other field and removes only that suggestion, so a
    withdrawal cannot also send one.
    """
    cli.run("init")
    sent = call("suggest", project=cli.root.name, title="Waiting")
    ident, path = sent.split("  ")
    assert call("inbox")[0]["id"] == ident
    for kwargs in (
        {"title": ""},
        {"description": ""},
        {"task": ""},
        {"create": True},
        {"observation": True},
    ):
        with pytest.raises(ToolError):
            call("suggest", project=cli.root.name, withdraw=ident, **kwargs)
    assert call("suggest", project=cli.root.name, withdraw=ident) == f"withdrew {ident} {path}"
    with pytest.raises(ToolError):
        call("suggest", project=cli.root.name)


def test_status_literal_matches_model(cli: CliRepo):
    """The MCP `Status` type lists exactly the model's statuses, so the tool schema cannot drift
    from what tickets accept.
    """
    assert get_args(Status) == STATUSES


def test_edit_adds_and_answers_question(cli: CliRepo):
    call("add", status="todo", title="Task", description="x")
    call("edit", id="1", question=["Who?"])
    edited = call("edit", id="1", answer=[(1, "Me.")])
    assert edited["questions"] == [{"index": 1, "checked": True, "text": "Who?", "answer": "Me."}]


def test_edit_dropped_with_summary(cli: CliRepo):
    """MCP `edit` drops a ticket with a summary and writes both to the file, matching the CLI."""
    call("add", status="todo", title="Task", description="x")
    edited = call("edit", id="1", status="dropped", summary="Superseded")
    assert edited["status"] == "dropped"
    assert edited["summary"] == "Superseded"
    assert "status: dropped" in (cli.root / "chitty/tasks/TASK-1--task.md").read_text()


def test_edit_dropped_requires_summary_without_writing(cli: CliRepo):
    """MCP `edit` refuses to drop a ticket without a summary and leaves the file untouched, so every
    drop records why.
    """
    call("add", status="todo", title="Task", description="x")
    path = cli.root / "chitty/tasks/TASK-1--task.md"
    before = path.read_bytes()
    with pytest.raises(ToolError, match="dropping TASK-1 needs a --summary saying why"):
        call("edit", id="1", status="dropped")
    assert path.read_bytes() == before


def test_list_dropped(cli: CliRepo):
    """MCP `list` shows dropped tickets only when asked for them, with the same JSON as the CLI."""
    call("add", status="todo", title="Task", description="x")
    call("edit", id="1", status="dropped", summary="Superseded")
    dropped = call("list", status=["dropped"])
    cli_dropped = cli.json("list", "-s", "dropped")
    for task in cli_dropped:
        assert task.pop("changed_on") == []
    assert dropped == cli_dropped
    assert [task["id"] for task in dropped] == ["TASK-1"]
    assert call("list") == []


def test_add_dropped_is_rejected_without_creating_file(cli: CliRepo):
    """MCP `add` refuses status `dropped` without creating a file, since a ticket is dropped later,
    with a reason.
    """
    before = set((cli.root / "chitty").rglob("*.md"))
    with pytest.raises(
        ToolError, match="create the ticket, then drop it with chitty edit -s dropped --summary"
    ):
        call("add", title="Task", description="x", status="dropped")
    assert set((cli.root / "chitty").rglob("*.md")) == before


def test_plain_add_in_a_linked_worktree_uses_default_context(
    cli: CliRepo, request: pytest.FixtureRequest, monkeypatch: pytest.MonkeyPatch
):
    """MCP `add` in a linked worktree uses the default context and a provisional ID, so tickets
    added on branches do not collide.
    """
    config = cli.root / "chitty.toml"
    config.write_text(
        config.read_text() + '\n[contexts.backlog]\nprefix = "BACKLOG"\nrandom_ids = true\n'
    )
    git = ["git", "-C", str(cli.root)]
    for command in (
        ["init", "--quiet", "-b", "main"],
        ["config", "user.email", "test@example.com"],
        ["config", "user.name", "Test"],
        ["add", "--all"],
        ["commit", "--quiet", "-m", "setup"],
    ):
        subprocess.run([*git, *command], check=True)
    worktree = cli.tmp / "worktree"
    subprocess.run([*git, "worktree", "add", "--quiet", "-b", "worker", str(worktree)], check=True)
    request.addfinalizer(
        lambda: subprocess.run([*git, "worktree", "remove", "--force", str(worktree)], check=True)
    )
    monkeypatch.chdir(worktree)

    with mock.patch("chitty.store._provisional_draw", return_value=0):
        task = call("add", status="todo", title="Idea", description="Description.")

    assert task["id"] == "TASK-BBBBBB"
    assert task["provisional"]


def test_tools_mirror_the_cli(cli: CliRepo):
    """The MCP server offers exactly this set of tools, so adding or removing one is a deliberate
    change matched in the CLI.
    """
    tools = asyncio.run(create_server(Path.cwd()).list_tools())
    assert sorted(t.name for t in tools) == sorted(
        [
            "add",
            "suggest",
            "whoami",
            "inbox",
            "list",
            "next",
            "show",
            "edit",
            "note",
            "fix",
            "renumber",
            "archive",
            "check",
            "path",
        ]
    )


def test_whoami_matches_the_cli(cli: CliRepo, monkeypatch: pytest.MonkeyPatch):
    """MCP `whoami` reports the same actor as the CLI, so both front ends credit history alike."""
    monkeypatch.setenv("PI_SESSION_ID", "session-123")
    assert call("whoami") == cli.run("whoami").stdout.strip()


def test_inbox_without_a_project_name_is_actionable(cli: CliRepo):
    """MCP `inbox` in a repository with no project name fails with a message that says so, so the
    agent knows what to fix.
    """
    cli.run("init")
    config = cli.root / "chitty.toml"
    config.write_text(config.read_text().replace(f'project = "{cli.root.name}"\n', ""))

    with pytest.raises(ToolError, match="this repository has no project name"):
        call("inbox")


def test_check_accepts_ids(cli: CliRepo):
    call("add", status="todo", title="Warning", description="placeholder")
    path = cli.root / "chitty/tasks/TASK-1--warning.md"
    path.write_text(path.read_text().replace("placeholder", "static/photos/*.jpg"))
    problems = call("check", paths=["1"])
    assert problems == cli.json("check", "1")
    assert len(problems) == 1
    assert problems[0]["path"] == str(path)
    assert problems[0]["severity"] == "warning"


def test_check_and_fix_include_problem_severity(cli: CliRepo):
    """MCP `check` and `fix` return the CLI's JSON, including each problem's severity."""
    call("add", status="todo", title="Warning", description="static/photos/*.jpg")

    assert call("check") == cli.json("check")
    assert call("fix") == cli.json("fix")


def test_add_difficulty(cli: CliRepo):
    """MCP `add` writes `difficulty` to the ticket."""
    call("add", status="todo", title="Difficulty", description="x", difficulty="medium")
    path = cli.root / "chitty/tasks/TASK-1--difficulty.md"
    assert "difficulty: medium" in path.read_text()


def test_edit_unsets_difficulty(cli: CliRepo):
    """MCP `edit` with an empty `difficulty` removes the field from the ticket."""
    call("add", status="todo", title="Difficulty", description="x")
    path = cli.root / "chitty/tasks/TASK-1--difficulty.md"
    path.write_text(path.read_text().replace("status: todo", "status: todo\ndifficulty: medium"))
    call("edit", id="1", difficulty="")
    assert "difficulty:" not in path.read_text()


def test_edit_rejects_invalid_difficulty_without_writing(cli: CliRepo):
    """MCP `edit` refuses an unknown `difficulty` without writing, so bad values never reach the
    file.
    """
    call("add", status="todo", title="Difficulty", description="x")
    path = cli.root / "chitty/tasks/TASK-1--difficulty.md"
    before = path.read_bytes()
    with pytest.raises(ToolError, match="difficulty"):
        call("edit", id="1", difficulty="hard")
    assert path.read_bytes() == before


def test_edit_replaces_text_in_description(cli: CliRepo):
    """`replace_in_description` applies each replacement in turn and logs one history entry, so
    agents can make small edits safely.
    """
    call(
        "add",
        status="todo",
        title="Description",
        description="Keep this phrase; retain that phrase.",
    )
    edited = call(
        "edit",
        id="1",
        replace_in_description=[("this phrase", "that phrase"), ("retain", "preserve")],
    )
    assert edited["description"] == "Keep that phrase; preserve that phrase."
    assert edited["history"].count("changed description") == 1


def test_edit_replaces_notes(cli: CliRepo):
    """`set_notes` replaces all notes and records it in history, so tidying notes keeps an audit
    trail.
    """
    call("add", status="todo", title="Notes", description="x", note=["First", "Second"])
    edited = call("edit", id="1", set_notes="Only this")
    assert edited["notes"] == "Only this"
    assert "replaced notes" in edited["history"]


def test_edit_replaces_criterion_in_place_and_keeps_tick(cli: CliRepo):
    """`set_ac` rewrites one criterion in place without changing its tick."""
    call("add", status="todo", title="Criteria", description="x", ac=["One", "Two", "Three"])
    call("edit", id="1", check=[2])

    call("edit", id="1", set_ac=[(2, "Reworded")])

    assert [(c["checked"], c["text"]) for c in cli.json("show", "1")["acceptance_criteria"]] == [
        (False, "One"),
        (True, "Reworded"),
        (False, "Three"),
    ]


def test_same_json_as_cli(cli: CliRepo):
    """MCP tools return the same JSON as the CLI for add, edit, show, note, list, path, check
    and archive, so the front ends cannot diverge.
    """
    config = cli.root / "chitty.toml"
    config.write_text(config.read_text().replace('\n[contexts.human]\nprefix = "HUMAN"\n', "\n"))
    added = call("add", status="todo", title="Hi", description="x", ac=["One"], label=["cli"])
    shown = cli.json("show", "1")
    shown.pop("running")
    assert shown.pop("dependency_marker") is None
    assert shown.pop("changed_on") == []
    assert added == shown
    edited = call("edit", id="1", status="doing", check=[1], plan="Do it.", note="Started.")
    assert "todo → doing" in edited["history"]
    assert "ticked acceptance criteria" in edited["history"]
    shown = cli.json("show", "1")
    shown.pop("running")
    assert call("show", id="TASK-1") == {**shown, "running": None}
    call("note", id="1", text="Started.")
    noted = cli.json("show", "1")
    noted.pop("running")
    assert call("show", id="1") == {**noted, "running": None}
    cli_list = cli.json("list", "-s", "doing")
    for task in cli_list:
        assert task.pop("changed_on") == []
    assert call("list", status=["doing"]) == cli_list
    assert call("path", id="1") == cli.json("path", "1")
    assert call("check") == []
    assert call("archive", id="1")["archived"]


def test_archives_every_done_task_without_an_id(cli: CliRepo, monkeypatch: pytest.MonkeyPatch):
    """MCP `archive` with no ID archives every done ticket in every context."""
    call("add", status="todo", title="Done", description="x")
    ticket_file(cli.root, "human", "HUMAN-1", "x", title="Human done")
    call("edit", id="1", status="review")
    monkeypatch.setenv("CHITTY_ACTOR", "reviewer")
    call("edit", id="1", status="done", note="Reviewed: ready.")
    monkeypatch.setenv("CHITTY_ACTOR", "test-agent")
    call("edit", id="HUMAN-1", status="review")
    monkeypatch.setenv("CHITTY_ACTOR", "reviewer")
    call("edit", id="HUMAN-1", status="done", note="Reviewed: ready.")

    archived = call("archive")

    assert [task["id"] for task in archived] == ["TASK-1", "HUMAN-1"]


def test_adds_backlog_without_a_description(cli: CliRepo):
    """MCP `add` refuses `done` without a review, but a backlog ticket may skip its description and
    gets a placeholder.
    """
    with pytest.raises(ToolError, match="requires -s review first"):
        call("add", title="Done immediately", description="x", status="done")
    task = call("add", title="Explore sync", status="backlog")

    assert task["status"] == "backlog"
    assert task["description"] == "This ticket needs refining."


def test_review_verdict_is_required_and_complete(cli: CliRepo, monkeypatch: pytest.MonkeyPatch):
    """Moving `review` to `done` needs a verdict line for every criterion, and a refused edit writes
    nothing, so reviews are complete.
    """
    call("add", status="todo", title="Review", description="x", ac=["One"])
    call("edit", id="1", status="review")
    monkeypatch.setenv("CHITTY_ACTOR", "reviewer")
    before = call("show", id="1")
    with pytest.raises(ToolError, match="missing 1"):
        call("edit", id="1", status="done", note="Reviewed: ready.")
    assert call("show", id="1") == before
    completed = call("edit", id="1", status="done", note="Reviewed: ready.\n1: pass - complete")
    assert completed["status"] == "done"


def test_errors_reach_the_client(cli: CliRepo):
    """Store errors reach MCP clients as `ToolError` with their message, so agents see why a call
    failed.
    """
    with pytest.raises(ToolError, match="no task TASK-9"):
        call("show", id="9")
    with pytest.raises(ToolError, match="nothing to change"):
        call("edit", id="9")
    call("add", status="todo", title="Review", description="x")
    call("edit", id="1", status="review")
    with pytest.raises(ToolError, match="review → doing requires --note"):
        call("edit", id="1", status="doing")


def test_cross_branch_write_error_matches_the_cli(cli: CliRepo):
    """MCP refuses to write a ticket whose newer copy is on another branch and names the branch,
    like the CLI.
    """

    def git(*args: str) -> None:
        subprocess.run(["git", *args], cwd=cli.root, check=True, capture_output=True)

    commit_seconds = 0

    def commit(message: str) -> None:
        nonlocal commit_seconds
        commit_seconds += 1
        environment = {
            **os.environ,
            "GIT_AUTHOR_DATE": f"2026-10-23T00:00:{commit_seconds:02}+00:00",
            "GIT_COMMITTER_DATE": f"2026-10-23T00:00:{commit_seconds:02}+00:00",
        }
        git("add", "--all")
        subprocess.run(
            ["git", "commit", "--quiet", "-m", message],
            cwd=cli.root,
            check=True,
            capture_output=True,
            env=environment,
        )

    git("init", "--quiet")
    git("config", "user.email", "test@example.com")
    git("config", "user.name", "Test")
    git("branch", "-M", "main")
    call("add", status="todo", title="Task", description="x")
    commit("main task")
    git("checkout", "--quiet", "-b", "task-1")
    path = cli.root / "chitty/tasks/TASK-1--task.md"
    path.write_text(path.read_text().replace("status: todo", "status: doing"))
    commit("claim task")
    git("checkout", "--quiet", "main")

    with pytest.raises(ToolError, match="task-1"):
        call("note", id="1", text="Blocked.")


def test_guide_resource(cli: CliRepo):
    """The MCP guide resource and server instructions are the repository guide, so MCP agents get
    the same guidance as the CLI.
    """
    server = create_server(Path.cwd())
    contents = asyncio.run(server.read_resource("chitty://guide"))
    assert [c.content for c in contents] == [repository_guide(Path.cwd())]  # type: ignore[union-attr]
    assert server.instructions == repository_guide(Path.cwd())


def test_mcp_module_uses_no_underscore_names_from_the_library():
    """`mcp.py` uses only public names, so an MCP library upgrade cannot
    quietly break the server through private internals.
    """
    tree = ast.parse(
        (Path(__file__).resolve().parent.parent / "src" / "chitty" / "mcp.py").read_text()
    )
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom) and (node.module or "").startswith("mcp"):
            for alias in node.names:
                assert not alias.name.startswith("_"), alias.name
        if isinstance(node, ast.Attribute) and node.attr.startswith("_"):
            assert node.attr in {"__cause__", "__name__"}, node.attr


def test_inbox_similar(cli: CliRepo):
    cli.run("init")
    cli.run("add", "-s", "todo", "quartz zephyr", "-d", "x")
    cli.run("suggest", cli.root.name, "quartz zephyr", "-d", "x")
    assert call("inbox")[0]["similar"] == [
        {"id": "TASK-1", "status": "todo", "title": "quartz zephyr"}
    ]
    assert "similar" not in call("inbox", project=cli.root.name)[0]


def test_mcp_pull_reports_skipped_suggestion(cli: CliRepo):
    cli.run("init")
    call("suggest", project=cli.root.name, title="Good", description="valid")
    sent = call("suggest", project=cli.root.name, title="Bad", description="valid")
    ident, filename = sent.split("  ")
    path = Path(filename)
    path.write_text(path.read_text().replace("valid", "an odd ` here"))
    result = call("inbox", pull=True)
    assert result["task_ids"] == ["TASK-1"]
    assert "unpaired backtick" in result["skipped"][ident]
    assert path.exists()
