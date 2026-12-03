"""`chitty guide` under each workflow."""

import os
import re
import sys
from datetime import date
from pathlib import Path
from unittest.mock import patch

import pytest
from click.testing import CliRunner

from chitty.cli import cli
from chitty.store import ROLE_NAMES, Repo, guide, managed_guide
from tests.conftest import RepoDirs
from tests.support import CONFIG


@pytest.fixture
def workflow_repo(repo: RepoDirs, monkeypatch: pytest.MonkeyPatch) -> RepoDirs:
    monkeypatch.chdir(repo.root)
    return repo


@pytest.fixture
def tickets_repo(workflow_repo: RepoDirs) -> RepoDirs:
    write_workflow(workflow_repo.root, "tickets")
    return workflow_repo


def write_workflow(root: Path, workflow: str) -> None:
    config = root / "chitty.toml"
    config.write_text(CONFIG.replace('workflow = "runner"', f'workflow = "{workflow}"'))


def invoke(*args: str):
    return CliRunner().invoke(cli, list(args), catch_exceptions=False)


def test_direct_guide_refuses_non_runner_workflows(tickets_repo: RepoDirs, subtests):
    """`guide()` rejects unknown workflows and, under `tickets`, every role but plan,
    cold-read and setup, so runner-only guidance never reaches a repo without a runner.
    """
    from chitty.errors import ChittyError

    root = tickets_repo.root
    for role in ROLE_NAMES:
        for workflow in ("bogus", "", "Runner"):
            with (
                subtests.test(role=role, workflow=workflow),
                pytest.raises(ChittyError, match="unknown workflow"),
            ):
                guide(role, directory=root, workflow=workflow)
        with subtests.test(role=role, workflow="tickets"):
            if role in {"plan", "cold-read", "setup"}:
                assert guide(role, directory=root, workflow="tickets") == guide(
                    role, directory=root, workflow="runner"
                )
            else:
                with pytest.raises(ChittyError, match='needs workflow = "runner"'):
                    guide(role, directory=root, workflow="tickets")


def test_each_role_guide_is_refused(tickets_repo: RepoDirs, subtests):
    """`chitty guide <role>` fails with no output for runner-only roles under `tickets`,
    so agents are told to change the config rather than given guidance they cannot follow.
    """
    for role in set(ROLE_NAMES) - {"plan", "cold-read", "setup"}:
        for args in ((role,), (role, "TASK-1")):
            with subtests.test(args=args):
                assert_refused(role, args)


def test_planning_guides(tickets_repo: RepoDirs, subtests):
    """Plan, cold-read and setup guides still work under `tickets`, and `cold-read TASK-1`
    refuses a ticket not in `cold-read`, so readers only read tickets being planned.
    """
    root = tickets_repo.root
    for role in ("plan", "cold-read", "setup"):
        with subtests.test(role=role):
            result = invoke("guide", role)
            assert result.exit_code == 0, result.output
            assert result.stdout == guide(role, directory=root, workflow="runner")
    for role in ("plan", "setup"):
        result = invoke("guide", role, "TASK-1")
        assert result.exit_code == 1
        assert "does not take a ticket ID" in result.stderr

    store = Repo.open(root)
    with patch.dict(os.environ, {"CHITTY_ACTOR": "test-agent"}):
        for status in ("cold-read", "todo"):
            store.add(
                store.context("tasks"),
                status,
                "Description",
                [],
                {"status": status},
                date(2026, 1, 1),
            )
    result = invoke("guide", "cold-read", "TASK-1")
    assert result.exit_code == 0, result.output
    assert result.stdout == (
        f"Work only on Chitty ticket TASK-1.\n\nWork in `{root}` "
        f"and run Chitty there as `{Path(sys.executable).parent / 'chitty'}`.\n\n"
    ) + guide("cold-read", directory=root, workflow="runner")
    result = invoke("guide", "cold-read", "TASK-2")
    assert result.exit_code == 1
    assert "not cold-read" in result.stderr


def assert_refused(role, args):
    result = invoke("guide", *args)
    assert result.exit_code == 1
    assert result.stdout == ""
    assert f'chitty guide {role} needs workflow = "runner" in the Chitty config' in result.stderr


def test_general_guide_and_help(tickets_repo: RepoDirs):
    """`chitty guide` prints the tickets guide and its help hides runner-only roles,
    so a `tickets` repo never advertises commands it refuses.
    """
    result = invoke("guide")
    assert result.exit_code == 0
    assert result.stdout == managed_guide("tickets")
    help_result = invoke("guide", "--help")
    assert help_result.exit_code == 0
    help_text = help_result.stdout
    for role in set(ROLE_NAMES) - {"plan", "cold-read", "setup"}:
        assert re.search(rf"\b{re.escape(role)}\b", help_text, re.IGNORECASE) is None
    for example in (
        "chitty guide",
        "chitty guide plan",
        "chitty guide cold-read TASK-12",
        "chitty guide setup",
    ):
        assert example in help_text


def test_runner_guides(
    workflow_repo: RepoDirs, subtests, tmp_path_factory: pytest.TempPathFactory, monkeypatch
):
    """Under `runner` every role prints its role file, inside or outside a repo,
    so the CLI serves the guide text unchanged.
    """
    assert_compatibility(subtests)
    monkeypatch.chdir(tmp_path_factory.mktemp("outside"))
    assert_compatibility(subtests)


def assert_compatibility(subtests):
    roles = Path(__file__).resolve().parents[1] / "src/chitty/roles"
    signals = (roles / "property-signals.md").read_text().rstrip()
    for role in ROLE_NAMES:
        text = (roles / f"{role}.md").read_text().replace("<!-- property-signals -->", signals)
        cases: list[tuple[str, ...]] = [()]
        if role not in {"plan", "setup", "cold-read"}:
            cases.append(("TASK-1",))
        for args in cases:
            with subtests.test(role=role, args=args):
                result = invoke("guide", role, *args)
                expected = ("Work only on Chitty ticket TASK-1.\n\n" if args else "") + text
                assert (result.exit_code, result.stderr, result.stdout) == (0, "", expected)
    help_result = invoke("guide", "--help")
    assert help_result.exit_code == 0
    assert_runner_help(help_result.stdout)


def assert_runner_help(help_text):
    command = cli.commands["guide"]
    assert command.help is not None
    expected = " ".join(command.help.replace("\b", "").split())
    assert expected in " ".join(help_text.split())


def test_outside_repository_and_broken_config(
    workflow_repo: RepoDirs, monkeypatch: pytest.MonkeyPatch
):
    """Outside a repo `chitty guide` uses the runner guides, and a bad `workflow` value
    fails loudly while `--help` still works, so a config typo never hides help.
    """
    monkeypatch.chdir(workflow_repo.tmp)
    assert invoke("guide", "work").stdout == guide(
        "work", directory=workflow_repo.tmp, workflow="runner"
    )
    assert "chitty guide work TASK-12" in invoke("guide", "--help").stdout
    monkeypatch.chdir(workflow_repo.root)
    write_workflow(workflow_repo.root, "bogus")
    broken = invoke("guide", "work")
    assert broken.exit_code == 1
    assert "workflow" in broken.stderr
    help_result = invoke("guide", "--help")
    assert help_result.exit_code == 0
    assert_runner_help(help_result.stdout)
