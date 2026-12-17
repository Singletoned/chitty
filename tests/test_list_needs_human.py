import asyncio
import json
import shutil
from pathlib import Path

import pytest
from click.testing import CliRunner
from hypothesis import given
from hypothesis import strategies as st
from mcp.types import CallToolResult

from chitty.cli import cli
from chitty.config import load_repo_config
from chitty.mcp import create_server
from chitty.model import STATUSES
from chitty.selection import NEEDS_HUMAN_ORDER, needs_human, priority_rank
from tests.conftest import RepoDirs
from tests.support import ticket_file


@pytest.fixture
def root(repo: RepoDirs, monkeypatch: pytest.MonkeyPatch) -> Path:
    monkeypatch.setenv("CHITTY_ACTOR", "test-agent")
    monkeypatch.chdir(repo.root)
    return repo.root


def invoke(*args):
    return CliRunner().invoke(cli, list(args), catch_exceptions=False)


@given(
    st.lists(
        st.tuples(
            st.sampled_from(["tasks", "human"]),
            st.sampled_from(STATUSES),
            st.sampled_from([None, "human", "untestable", "plan-loop"]),
            st.booleans(),
            st.sampled_from([None, "high", "medium", "low"]),
        ),
        min_size=1,
        max_size=8,
    )
)
def test_lists_exactly_tickets_needing_a_person(root: Path, cases):
    """`chitty list --owner human` shows exactly the tickets `needs_human` picks, in
    status, bug, then priority order, so people see the most urgent first.
    """
    shutil.rmtree(root / "chitty", ignore_errors=True)
    expected = set()
    for i, (context, status, owner, bug, priority) in enumerate(cases):
        prefix = "TASK" if context == "tasks" else "HUMAN"
        ticket_file(
            root,
            context,
            f"{prefix}-{i + 1}",
            "Description",
            title=f"Ticket {i}",
            status=status,
            owner=owner,
            labels=["bug"] if bug else [],
            priority=priority,
        )
        if needs_human(status, owner):
            expected.add(f"Ticket {i}")
    result = invoke("list", "--owner", "human", "--json")
    assert result.exit_code == 0, result.output
    tasks = json.loads(result.stdout)
    assert len(tasks) == len(expected)
    assert {task["title"] for task in tasks} == expected
    alias = invoke("list", "--owner", "@human", "--json")
    assert alias.exit_code == 0, alias.output
    assert [t["id"] for t in json.loads(alias.stdout)] == [t["id"] for t in tasks]
    response = asyncio.run(create_server(root).call_tool("list", {"owner": "human"}))
    assert isinstance(response, CallToolResult)
    assert response.structured_content is not None
    mcp_tasks = response.structured_content.get("result", response.structured_content)
    assert [t["id"] for t in mcp_tasks] == [t["id"] for t in tasks]
    priorities = load_repo_config(root).priority_names
    keys = [
        (
            NEEDS_HUMAN_ORDER.index(t["status"]),
            "bug" not in t["labels"],
            priority_rank(t["priority"], priorities),
        )
        for t in tasks
    ]
    assert keys == sorted(keys)


@given(
    st.lists(
        st.tuples(
            st.sampled_from(["tasks", "human"]),
            st.sampled_from(STATUSES),
            st.sampled_from([None, "human", "untestable", "plan-loop"]),
            st.booleans(),
            st.sampled_from([None, "high", "medium", "low"]),
        ),
        max_size=8,
    ),
    st.integers(min_value=1, max_value=10),
    st.sampled_from([None, "work", "review"]),
)
def test_human_next_matches_list(root: Path, cases, count: int, mode: str | None):
    shutil.rmtree(root / "chitty", ignore_errors=True)
    for i, (context, status, owner, bug, priority) in enumerate(cases):
        prefix = "TASK" if context == "tasks" else "HUMAN"
        ticket_file(
            root,
            context,
            f"{prefix}-{i + 1}",
            "Description",
            title=f"Ticket {i}",
            status=status,
            owner=owner,
            labels=["bug"] if bug else [],
            priority=priority,
        )
    listed = invoke("list", "--owner", "human", "--json")
    assert listed.exit_code == 0, listed.output
    tasks = json.loads(listed.stdout)
    if mode:
        statuses = ("todo", "doing") if mode == "work" else ("review",)
        tasks = [task for task in tasks if task["status"] in statuses]
    args = ("--mode", mode) if mode else ()
    result = invoke("next", "--owner", "human", "--count", str(count), "--json", *args)
    if not tasks:
        assert result.exit_code != 0
        assert "no next ticket" in result.output
    else:
        assert result.exit_code == 0, result.output
        queue = json.loads(result.stdout)
        assert [item["id"] for item in queue] == [task["id"] for task in tasks[:count]]
        assert [item["mode"] for item in queue] == [
            "review" if task["status"] == "review" else "work" for task in tasks[:count]
        ]


def test_human_next_cli_and_mcp(root: Path):
    ticket_file(
        root, "human", "HUMAN-1", "Description", title="Review", status="review", owner="human"
    )
    result = invoke("next", "--owner", "human")
    assert result.exit_code == 0, result.output
    assert result.stdout == "review HUMAN-1\n"
    response = asyncio.run(create_server(root).call_tool("next", {"owner": "human"}))
    assert isinstance(response, CallToolResult)
    assert response.structured_content is not None
    assert response.structured_content.get("result", response.structured_content) == {
        "mode": "review",
        "id": "HUMAN-1",
    }


def test_human_next_label_filter(root: Path):
    ticket_file(
        root, "tasks", "TASK-1", "Description", title="Blocked", status="blocked", labels=["bug"]
    )
    assert invoke("next", "--owner", "human", "-l", "bug").stdout == "work TASK-1\n"
    result = invoke("next", "--owner", "human", "-l", "missing")
    assert result.exit_code == 3
    assert "1 eligible tickets excluded by labels" in result.output


def test_next_empty_owner_and_run_human_refused(root: Path):
    for command, owner in (("next", ""), ("run", "human")):
        result = invoke(command, "--owner", owner)
        assert result.exit_code != 0
        assert "--owner must name an agent" in result.output


def test_needs_human_rule():
    """`needs_human` picks errors, blocks, approvals, human-owned
    tickets, and skips plan-loop, review and finished ones.
    """
    for status in ("error", "blocked", "to-approve"):
        for owner in (None, "human", "untestable", "plan-loop"):
            assert needs_human(status, owner)
    for case in [
        ("todo", "human"),
        ("planning", "human"),
    ]:
        assert needs_human(*case), case
    for case in [
        ("todo", "untestable"),
        ("todo", "plan-loop"),
        ("planning", "plan-loop"),
        ("review", None),
        ("done", None),
        ("backlog", None),
    ]:
        assert not needs_human(*case), case


def test_other_filters_apply(root: Path):
    for i, (title, owner, status, label) in enumerate(
        [
            ("Needle match", "human", "todo", "bug"),
            ("Needle other owner", "codex", "blocked", "bug"),
            ("Needle other label", "human", "todo", "cli"),
            ("Different title", "human", "todo", "bug"),
        ]
    ):
        ticket_file(
            root,
            "tasks",
            f"TASK-{i + 1}",
            "Description",
            title=title,
            status=status,
            owner=owner,
            labels=[label],
        )
    result = invoke("list", "--owner", "human", "-l", "bug", "--search", "Needle", "--json")
    assert result.exit_code == 0, result.output
    assert [task["title"] for task in json.loads(result.stdout)] == [
        "Needle other owner",
        "Needle match",
    ]


def test_human_list_positional_and_views(root: Path):
    ticket_file(
        root, "tasks", "TASK-1", "Description", title="Blocked", status="blocked", owner="codex"
    )
    blockers = invoke("list", "@human", "--blockers")
    assert blockers.exit_code == 0
    assert blockers.stdout == ""
    assert "Blocked" in invoke("list", "@human", "--by-epic").stdout
    assert json.loads(invoke("list", "@human", "--due-before", "2030-01-01", "--json").stdout) == []
    for option in (("-s", "todo"), ("--all",), ("--queue",)):
        assert invoke("list", "@human", *option).exit_code == 2


def test_other_owner_remains_an_exact_match(root: Path):
    ticket_file(root, "tasks", "TASK-1", title="Codex", owner="codex")
    ticket_file(root, "tasks", "TASK-2", title="Human", owner="human")
    result = invoke("list", "--owner", "codex", "--json")
    assert result.exit_code == 0, result.output
    assert [task["title"] for task in json.loads(result.stdout)] == ["Codex"]


def test_human_list_reports_broken_dependencies(root: Path):
    ticket_file(
        root,
        "tasks",
        "TASK-1",
        title="Broken",
        status="planning",
        owner="human",
        depends_on=["TASK-99"],
    )
    result = invoke("list", "--owner", "human")
    assert result.exit_code == 0, result.output
    assert "Broken" in result.stdout
    assert "warning: TASK-1 depends on TASK-99" in result.stderr


def test_rejects_incompatible_options(root: Path, subtests: pytest.Subtests):
    for args in [
        ("--needs-human",),
        ("--owner", "human", "-s", "todo"),
        ("--owner", "human", "--all"),
        ("--owner", "human", "--queue"),
    ]:
        with subtests.test(args=args):
            result = invoke("list", *args)
            assert result.exit_code == 2, result.output
