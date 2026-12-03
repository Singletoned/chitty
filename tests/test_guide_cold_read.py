from datetime import date
from pathlib import Path

import pytest
from click.testing import CliRunner
from hypothesis import given
from hypothesis import strategies as st

from chitty.cli import cli
from chitty.model import STATUSES, parse
from chitty.store import Repo, guide
from tests.conftest import RepoDirs


@pytest.fixture
def ticket(repo: RepoDirs, monkeypatch: pytest.MonkeyPatch) -> Path:
    """Chdir into the repository and add TASK-1 in `cold-read`; return its path."""
    monkeypatch.chdir(repo.root)
    monkeypatch.setenv("CHITTY_ACTOR", "test-agent")
    store = Repo.open(repo.root)
    return store.add(
        store.context("tasks"),
        "Ticket",
        "Description",
        [],
        {"status": "cold-read"},
        date(2026, 1, 1),
    ).task.path


def test_names_the_ticket_first(repo: RepoDirs, ticket: Path):
    """`chitty guide cold-read TASK-1` puts the ticket line before the guide, so the reader knows
    which ticket to read.
    """
    result = CliRunner().invoke(cli, ["guide", "cold-read", "TASK-1"], catch_exceptions=False)
    assert result.exit_code == 0, result.output
    assert result.stdout == "Work only on Chitty ticket TASK-1.\n\n" + guide(
        "cold-read", directory=repo.root, workflow="runner"
    )


def test_outside_repository_refuses_ticket(
    repo: RepoDirs, ticket: Path, monkeypatch: pytest.MonkeyPatch
):
    """Asking for a ticket's cold-read guide outside a repo fails with nothing on stdout, so no
    reader runs on a bad prompt.
    """
    monkeypatch.chdir(repo.tmp)
    result = CliRunner().invoke(cli, ["guide", "cold-read", "TASK-1"], catch_exceptions=False)
    assert result.exit_code == 1
    assert result.stdout == ""
    assert result.stderr


def test_missing_ticket_is_refused(ticket: Path):
    """A cold-read guide for an unknown ticket fails naming it, with nothing on stdout."""
    result = CliRunner().invoke(cli, ["guide", "cold-read", "TASK-2"], catch_exceptions=False)
    assert result.exit_code == 1
    assert result.stdout == ""
    assert "TASK-2" in result.stderr


@given(status=st.sampled_from(STATUSES))
def test_ticket_status(repo: RepoDirs, ticket: Path, status):
    """The cold-read guide is given only for a ticket in `cold-read`; any other status is refused,
    naming it.
    """
    ticket.write_text(parse(ticket.read_text()).with_field("status", status).render())
    result = CliRunner().invoke(cli, ["guide", "cold-read", "TASK-1"], catch_exceptions=False)
    if status == "cold-read":
        assert result.exit_code == 0, result.output
        assert result.stdout == "Work only on Chitty ticket TASK-1.\n\n" + guide(
            "cold-read", directory=repo.root, workflow="runner"
        )
    else:
        assert result.exit_code == 1, result.output
        assert result.stdout == ""
        assert f"TASK-1 is {status} in this checkout, not cold-read" in result.stderr
