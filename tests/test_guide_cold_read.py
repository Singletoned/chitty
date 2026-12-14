import sys
from datetime import date
from pathlib import Path
from tempfile import TemporaryDirectory

import pytest
from click.testing import CliRunner
from hypothesis import given
from hypothesis import strategies as st

from chitty.cli import cli
from chitty.model import STATUSES, parse
from chitty.store import Repo, guide
from tests.conftest import RepoDirs, make_repo
from tests.support import git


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
    assert result.stdout == (
        f"Work only on Chitty ticket TASK-1.\n\nWork in `{repo.root}` "
        f"and run Chitty there as `{Path(sys.executable).parent / 'chitty'}`.\n\n"
    ) + guide("cold-read", directory=repo.root, workflow="runner")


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
        assert result.stdout == (
            f"Work only on Chitty ticket TASK-1.\n\nWork in `{repo.root}` "
            f"and run Chitty there as `{Path(sys.executable).parent / 'chitty'}`.\n\n"
        ) + guide("cold-read", directory=repo.root, workflow="runner")
    else:
        assert result.exit_code == 1, result.output
        assert result.stdout == ""
        assert f"TASK-1 is {status} in this checkout, not cold-read" in result.stderr
        assert "chitty cold-read TASK-1" in result.stderr
        assert "planning" in result.stderr


@given(statuses=st.lists(st.sampled_from(STATUSES), max_size=3), main_has_ticket=st.booleans())
def test_finds_plan_worktree(monkeypatch: pytest.MonkeyPatch, statuses, main_has_ticket):
    with TemporaryDirectory() as tmp, monkeypatch.context() as env:
        repo = make_repo(Path(tmp), env)
        env.chdir(repo.root)
        env.setenv("CHITTY_ACTOR", "test-agent")
        git(repo.root, "init", "--quiet", "-b", "main")
        git(repo.root, "config", "user.email", "test@example.com")
        git(repo.root, "config", "user.name", "Test")

        def add_ticket(root: Path, status: str) -> Path:
            store = Repo.open(root)
            return store.add(
                store.context("tasks"),
                "Ticket",
                "Description",
                [],
                {"status": status},
                date(2026, 1, 1),
            ).task.path

        ticket = add_ticket(repo.root, "planning") if main_has_ticket else None
        git(repo.root, "add", ".")
        git(repo.root, "commit", "--quiet", "-m", "main ticket")
        matches = []
        for i, status in enumerate(statuses):
            worktree = repo.root / ".worktrees" / f"plan-{i}"
            git(repo.root, "worktree", "add", "--quiet", "-b", f"plan-{i}", str(worktree))
            if ticket is not None:
                copy = worktree / ticket.relative_to(repo.root)
                copy.write_text(parse(copy.read_text()).with_field("status", status).render())
            else:
                created = add_ticket(worktree, "planning")
                copy = created.with_name("TASK-1--ticket.md")
                text = created.read_text().replace(created.name.split("--")[0], "TASK-1")
                created.unlink()
                copy.write_text(parse(text).with_field("status", status).render())
            git(worktree, "add", str(copy))
            git(worktree, "commit", "--quiet", "--allow-empty", "-m", status)
            if status == "cold-read":
                matches.append(worktree)
        result = CliRunner().invoke(cli, ["guide", "cold-read", "TASK-1"], catch_exceptions=False)
        if len(matches) == 1:
            assert result.exit_code == 0, result.output
            executable = Path(sys.executable).parent / "chitty"
            assert executable.is_file()
            assert result.stdout.split("\n\n")[1] == (
                f"Work in `{matches[0]}` and run Chitty there as `{executable}`."
            )
        else:
            assert result.exit_code == 1
            assert result.stdout == ""
            if not matches:
                if main_has_ticket:
                    assert "TASK-1 is planning in this checkout, not cold-read;" in result.stderr
                else:
                    assert "TASK-1 has no copy in this checkout" in result.stderr
                assert "chitty cold-read TASK-1" in result.stderr
                assert "planning" in result.stderr
            else:
                assert all(str(path) in result.stderr for path in matches)
