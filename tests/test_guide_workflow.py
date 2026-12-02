"""`chitty guide` under each workflow."""

import os
import re
import tempfile
import unittest
from datetime import date
from pathlib import Path
from unittest.mock import patch

import pytest
from click.testing import CliRunner

from chitty.cli import cli
from chitty.store import ROLE_NAMES, Repo, guide, managed_guide
from tests.support import CONFIG, RepoTestCase


class GuideWorkflowTestCase(RepoTestCase):
    def setUp(self):
        super().setUp()
        previous = os.getcwd()
        os.chdir(self.root)
        self.addCleanup(os.chdir, previous)

    def write_workflow(self, workflow: str) -> None:
        config = self.root / "chitty.toml"
        config.write_text(CONFIG.replace('workflow = "runner"', f'workflow = "{workflow}"'))

    def invoke(self, *args: str):
        return CliRunner().invoke(cli, list(args), catch_exceptions=False)


class TestRoleGuidesUnderTickets(GuideWorkflowTestCase):
    def setUp(self):
        super().setUp()
        self.write_workflow("tickets")

    def test_direct_guide_refuses_non_runner_workflows(self):
        from chitty.errors import ChittyError

        for role in ROLE_NAMES:
            for workflow in ("bogus", "", "Runner"):
                with (
                    self.subTest(role=role, workflow=workflow),
                    pytest.raises(ChittyError, match="unknown workflow"),
                ):
                    guide(role, directory=self.root, workflow=workflow)
            with self.subTest(role=role, workflow="tickets"):
                if role in {"plan", "cold-read"}:
                    assert guide(role, directory=self.root, workflow="tickets") == guide(
                        role, directory=self.root, workflow="runner"
                    )
                else:
                    with pytest.raises(ChittyError, match='needs workflow = "runner"'):
                        guide(role, directory=self.root, workflow="tickets")

    def test_each_role_guide_is_refused(self):
        for role in set(ROLE_NAMES) - {"plan", "cold-read"}:
            for args in ((role,), (role, "TASK-1")):
                with self.subTest(args=args):
                    self.assert_refused(role, args)

    def test_planning_guides(self):
        for role in ("plan", "cold-read"):
            with self.subTest(role=role):
                result = self.invoke("guide", role)
                assert result.exit_code == 0, result.output
                assert result.stdout == guide(role, directory=self.root, workflow="runner")
        result = self.invoke("guide", "plan", "TASK-1")
        assert result.exit_code == 1
        assert "does not take a ticket ID" in result.stderr

        repo = Repo.open(self.root)
        with patch.dict(os.environ, {"CHITTY_ACTOR": "test-agent"}):
            for status in ("cold-read", "todo"):
                repo.add(
                    repo.context("tasks"),
                    status,
                    "Description",
                    [],
                    {"status": status},
                    date(2026, 1, 1),
                )
        result = self.invoke("guide", "cold-read", "TASK-1")
        assert result.exit_code == 0, result.output
        assert result.stdout == "Work only on Chitty ticket TASK-1.\n\n" + guide(
            "cold-read", directory=self.root, workflow="runner"
        )
        result = self.invoke("guide", "cold-read", "TASK-2")
        assert result.exit_code == 1
        assert "not cold-read" in result.stderr

    def assert_refused(self, role, args):
        result = self.invoke("guide", *args)
        assert result.exit_code == 1
        assert result.stdout == ""
        assert (
            f'chitty guide {role} needs workflow = "runner" in the Chitty config' in result.stderr
        )

    def test_general_guide_and_help(self):
        result = self.invoke("guide")
        assert result.exit_code == 0
        assert result.stdout == managed_guide("tickets")
        help_result = self.invoke("guide", "--help")
        assert help_result.exit_code == 0
        help_text = help_result.stdout
        for role in set(ROLE_NAMES) - {"plan", "cold-read"}:
            assert re.search(rf"\b{re.escape(role)}\b", help_text, re.IGNORECASE) is None
        for example in ("chitty guide", "chitty guide plan", "chitty guide cold-read TASK-12"):
            assert example in help_text


class TestRoleGuidesRunnerCompatibility(GuideWorkflowTestCase):
    def test_runner_guides(self):
        self.assert_compatibility()
        with tempfile.TemporaryDirectory() as directory:
            os.chdir(directory)
            try:
                self.assert_compatibility()
            finally:
                os.chdir(self.root)

    def assert_compatibility(self):
        roles = Path(__file__).resolve().parents[1] / "src/chitty/roles"
        signals = (roles / "property-signals.md").read_text().rstrip()
        for role in ROLE_NAMES:
            text = (roles / f"{role}.md").read_text().replace("<!-- property-signals -->", signals)
            cases: list[tuple[str, ...]] = [()]
            if role not in {"plan", "setup", "cold-read"}:
                cases.append(("TASK-1",))
            for args in cases:
                with self.subTest(role=role, args=args):
                    result = self.invoke("guide", role, *args)
                    expected = ("Work only on Chitty ticket TASK-1.\n\n" if args else "") + text
                    assert (result.exit_code, result.stderr, result.stdout) == (0, "", expected)
        help_result = self.invoke("guide", "--help")
        assert help_result.exit_code == 0
        self.assert_runner_help(help_result.stdout)

    def assert_runner_help(self, help_text):
        command = cli.commands["guide"]
        assert command.help is not None
        expected = " ".join(command.help.replace("\b", "").split())
        assert expected in " ".join(help_text.split())

    def test_outside_repository_and_broken_config(self):
        previous = os.getcwd()
        os.chdir(self.tmp)
        self.addCleanup(os.chdir, previous)
        assert self.invoke("guide", "work").stdout == guide(
            "work", directory=self.tmp, workflow="runner"
        )
        assert "chitty guide work TASK-12" in self.invoke("guide", "--help").stdout
        os.chdir(self.root)
        self.write_workflow("bogus")
        broken = self.invoke("guide", "work")
        assert broken.exit_code == 1
        assert "workflow" in broken.stderr
        help_result = self.invoke("guide", "--help")
        assert help_result.exit_code == 0
        self.assert_runner_help(help_result.stdout)


if __name__ == "__main__":
    unittest.main()
