import json
import os
import shutil

from click.testing import CliRunner
from hypothesis import given
from hypothesis import strategies as st

from chitty.cli import cli
from chitty.config import load_repo_config
from chitty.model import STATUSES
from chitty.selection import NEEDS_HUMAN_ORDER, needs_human, priority_rank
from tests.support import RepoTestCase


class TestListNeedsHuman(RepoTestCase):
    def setUp(self):
        super().setUp()
        os.environ["CHITTY_ACTOR"] = "test-agent"
        previous = os.getcwd()
        os.chdir(self.root)
        self.addCleanup(os.chdir, previous)

    def invoke(self, *args):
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
    def test_lists_exactly_tickets_needing_a_person(self, cases):
        shutil.rmtree(self.root / "chitty", ignore_errors=True)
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
            result = self.invoke(*args)
            self.assertEqual(result.exit_code, 0, result.output)
            if status in {"done", "dropped"}:
                path = self.root / result.stdout.split()[2]
                path.write_text(path.read_text().replace("status: todo", f"status: {status}"))
            if needs_human(status, context, owner):
                expected.add(f"Ticket {i}")
        result = self.invoke("list", "--needs-human", "--json")
        self.assertEqual(result.exit_code, 0, result.output)
        tasks = json.loads(result.stdout)
        self.assertEqual(len(tasks), len(expected))
        self.assertEqual({task["title"] for task in tasks}, expected)
        priorities = load_repo_config(self.root).priority_names
        keys = [
            (
                NEEDS_HUMAN_ORDER.index(t["status"]),
                "bug" not in t["labels"],
                priority_rank(t["priority"], priorities),
            )
            for t in tasks
        ]
        self.assertEqual(keys, sorted(keys))

    def test_needs_human_rule(self):
        for status in ("error", "blocked", "to-approve"):
            for context in ("tasks", "human"):
                for owner in (None, "human", "untestable", "plan-loop"):
                    self.assertTrue(needs_human(status, context, owner))
        for case in [
            ("todo", "human", None),
            ("planning", "tasks", "human"),
            ("todo", "tasks", "untestable"),
        ]:
            self.assertTrue(needs_human(*case), case)
        for case in [
            ("todo", "tasks", "plan-loop"),
            ("planning", "tasks", "plan-loop"),
            ("review", "tasks", None),
            ("done", "human", None),
            ("backlog", "human", None),
        ]:
            self.assertFalse(needs_human(*case), case)

    def test_other_filters_apply(self):
        for context, title, owner, label in [
            ("tasks", "Needle match", "human", "bug"),
            ("human", "Needle other context", "human", "bug"),
            ("tasks", "Needle other owner", "untestable", "bug"),
            ("tasks", "Needle other label", "human", "cli"),
            ("tasks", "Different title", "human", "bug"),
        ]:
            result = self.invoke(
                "add", title, "-c", context, "-d", "Description", "--owner", owner, "-l", label
            )
            self.assertEqual(result.exit_code, 0, result.output)
        result = self.invoke(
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
        self.assertEqual(result.exit_code, 0, result.output)
        self.assertEqual([task["title"] for task in json.loads(result.stdout)], ["Needle match"])

    def test_rejects_status_and_all(self):
        for args in [("-s", "todo"), ("--all",)]:
            with self.subTest(args=args):
                result = self.invoke("list", "--needs-human", *args)
                self.assertEqual(result.exit_code, 2, result.output)
                self.assertIn(
                    "--needs-human cannot be combined with --status or --all", result.output
                )
