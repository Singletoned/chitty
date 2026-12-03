import json
import shutil
from pathlib import Path

import pytest
from click.testing import CliRunner
from hypothesis import given
from hypothesis import strategies as st

from chitty.cli import cli
from chitty.config import load_repo_config
from chitty.model import STATUSES
from chitty.selection import NEEDS_HUMAN_ORDER, needs_human, priority_rank
from tests.conftest import RepoDirs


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
    """`chitty list --needs-human` shows exactly the tickets `needs_human` picks, in
    status, bug, then priority order, so people see the most urgent first.
    """
    shutil.rmtree(root / "chitty", ignore_errors=True)
    expected = set()
    for i, (context, status, owner, bug, priority) in enumerate(cases):
        args = [
            "add",
            f"Ticket {i}",
            "-c",
            context,
            "-s",
            "todo" if status in {"done", "dropped"} else status,
            "-d",
            "Description",
        ]
        if owner:
            args += ["--owner", owner]
        if bug:
            args += ["-l", "bug"]
        if priority:
            args += ["-p", priority]
        result = invoke(*args)
        assert result.exit_code == 0, result.output
        if status in {"done", "dropped"}:
            path = root / result.stdout.split()[2]
            path.write_text(path.read_text().replace("status: todo", f"status: {status}"))
        if needs_human(status, context, owner):
            expected.add(f"Ticket {i}")
    result = invoke("list", "--needs-human", "--json")
    assert result.exit_code == 0, result.output
    tasks = json.loads(result.stdout)
    assert len(tasks) == len(expected)
    assert {task["title"] for task in tasks} == expected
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


def test_needs_human_rule():
    """`needs_human` picks errors, blocks, approvals, human-context and human-owned
    tickets, and skips plan-loop, review and finished ones.
    """
    for status in ("error", "blocked", "to-approve"):
        for context in ("tasks", "human"):
            for owner in (None, "human", "untestable", "plan-loop"):
                assert needs_human(status, context, owner)
    for case in [
        ("todo", "human", None),
        ("planning", "tasks", "human"),
        ("todo", "tasks", "untestable"),
    ]:
        assert needs_human(*case), case
    for case in [
        ("todo", "tasks", "plan-loop"),
        ("planning", "tasks", "plan-loop"),
        ("review", "tasks", None),
        ("done", "human", None),
        ("backlog", "human", None),
    ]:
        assert not needs_human(*case), case


def test_other_filters_apply(root: Path):
    """`--needs-human` combines with context, label, owner and search filters."""
    for context, title, owner, label in [
        ("tasks", "Needle match", "human", "bug"),
        ("human", "Needle other context", "human", "bug"),
        ("tasks", "Needle other owner", "untestable", "bug"),
        ("tasks", "Needle other label", "human", "cli"),
        ("tasks", "Different title", "human", "bug"),
    ]:
        result = invoke(
            "add", title, "-c", context, "-d", "Description", "--owner", owner, "-l", label
        )
        assert result.exit_code == 0, result.output
    result = invoke(
        "list",
        "--needs-human",
        "-c",
        "tasks",
        "-l",
        "bug",
        "--owner",
        "human",
        "--search",
        "Needle",
        "--json",
    )
    assert result.exit_code == 0, result.output
    assert [task["title"] for task in json.loads(result.stdout)] == ["Needle match"]


def test_rejects_status_and_all(root: Path, subtests: pytest.Subtests):
    """`--needs-human` refuses `--status` and `--all`, which would contradict it."""
    for args in [("-s", "todo"), ("--all",)]:
        with subtests.test(args=args):
            result = invoke("list", "--needs-human", *args)
            assert result.exit_code == 2, result.output
            assert "--needs-human cannot be combined with --status or --all" in result.output
