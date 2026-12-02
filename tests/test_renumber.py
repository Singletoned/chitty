import asyncio
import os
import re
import subprocess
from pathlib import Path

from mcp_types import CallToolResult

from chitty.mcp import create_server
from tests.test_cli import CliTestCase
from tests.test_renumber_provisional import build_provisional_repo


class SharedIdFixture(CliTestCase):
    def make_shared_id(self):
        tasks = self.root / "chitty/tasks"
        for title in ("First", "Second"):
            self.run_cli("add", title, "-d", "Description.")
        self.run_cli("add", "Dependent", "-d", "Description.", "--depends-on", "1")
        self.run_cli("add", "Child", "-d", "Description.")
        child = tasks / "TASK-4--child.md"
        child.write_text(child.read_text().replace("status: ", "depends_on: [TASK-1]\nstatus: ", 1))
        # A merge left two files with `TASK-24`, and two tickets naming it.
        (tasks / "TASK-1--first.md").rename(tasks / "TASK-24--first.md")
        (tasks / "TASK-2--second.md").rename(tasks / "TASK-24--second.md")
        for name, old, new in (
            ("TASK-3--dependent.md", "- TASK-1\n", "- TASK-24\n"),
            ("TASK-4--child.md", "depends_on: [TASK-1]\n", "depends_on: [TASK-24]\n"),
        ):
            path = tasks / name
            text = path.read_text()
            assert old in text
            path.write_text(text.replace(old, new))
        self.tasks = tasks


class TestRenumber(SharedIdFixture):
    def setUp(self):
        super().setUp()
        self.make_shared_id()

    def snapshot(self) -> dict[Path, bytes]:
        return {path: path.read_bytes() for path in self.root.rglob("*") if path.is_file()}

    def test_renumbers_only_that_file_and_lists_references(self):
        assert "used by more than one file" in self.run_cli("check", exit_code=1).stdout
        before = self.snapshot()

        result = self.run_cli("renumber", "chitty/tasks/TASK-24--second.md")

        renumbered = self.tasks / "TASK-25--second.md"
        assert not (self.tasks / "TASK-24--second.md").exists()
        assert "moved_from: TASK-24\n" in renumbered.read_text()
        assert f"renumbered TASK-25 {renumbered}" in result.stdout
        for name in ("TASK-24--first.md", "TASK-3--dependent.md", "TASK-4--child.md"):
            path = self.tasks / name
            assert path.read_bytes() == before[path], name
        references = [line for line in result.stdout.splitlines() if line.startswith("check")]
        assert references == [
            f"check reference to TASK-24 in TASK-3 {self.tasks / 'TASK-3--dependent.md'}",
            f"check reference to TASK-24 in TASK-4 {self.tasks / 'TASK-4--child.md'}",
        ]
        self.run_cli("check")
        assert self.json("show", "25")["moved_from"] == "TASK-24"

    def test_refuses_without_changing_anything(self):
        before = self.snapshot()
        cases = (
            ("chitty.toml", "not a task file in a context"),
            ("chitty/tasks/TASK-99--missing.md", "not a task file in a context"),
        )
        for path, message in cases:
            with self.subTest(path):
                assert message in self.run_cli("renumber", path, exit_code=1).stderr
                assert self.snapshot() == before

    def test_id_errors_leave_files_unchanged(self):
        before = self.snapshot()
        result = self.run_cli("renumber", "TASK-24", exit_code=1)
        assert "TASK-24 is used by more than one file" in result.stderr
        assert self.snapshot() == before
        result = self.run_cli("renumber", "TASK-999", exit_code=1)
        assert result.stderr.strip() == "Error: no task TASK-999"
        assert self.snapshot() == before

    def test_accepts_an_archived_path_relative_to_the_working_directory(self):
        archive = self.tasks / "archive"
        archive.mkdir()
        (self.tasks / "TASK-24--second.md").rename(archive / "TASK-24--second.md")
        os.chdir(archive)

        self.run_cli("renumber", "TASK-24--second.md")

        assert "moved_from: TASK-24\n" in (archive / "TASK-25--second.md").read_text()
        assert (self.tasks / "TASK-24--first.md").exists()
        self.run_cli("check")

    def test_mcp_tool_matches_the_cli_json(self):
        result = asyncio.run(
            create_server(Path.cwd()).call_tool(
                "renumber", {"path": str(self.tasks / "TASK-24--second.md")}
            )
        )
        assert isinstance(result, CallToolResult)
        content = result.structured_content
        assert content is not None
        shown = self.json("show", "25")
        shown.pop("running")
        assert shown.pop("dependency_marker") is None
        assert shown.pop("changed_on") == []
        assert content["task"] == shown
        assert [reference["id"] for reference in content["references"]] == ["TASK-3", "TASK-4"]

    def test_json_lists_references(self):
        data = self.json("renumber", str(self.tasks / "TASK-24--first.md"))
        assert data["task"]["id"] == "TASK-25"
        assert data["references"] == [
            {"id": "TASK-3", "path": str(self.tasks / "TASK-3--dependent.md")},
            {"id": "TASK-4", "path": str(self.tasks / "TASK-4--child.md")},
        ]

    def test_help(self):
        help_text = self.run_cli("renumber", "--help").stdout
        assert "TICKET (ID or path)" in help_text
        assert "A unique ID is renumbered" in help_text
        assert "its references are rewritten" in help_text


class TestRenumberProvisionalId(CliTestCase):
    def test_cli_and_mcp_ids_match_path(self):
        build_provisional_repo(self.root, 1)
        subprocess.run(["git", "switch", "-c", "renumber-test"], check=True, capture_output=True)
        path = next((self.root / "chitty/tasks").glob("TASK-*--p0.md"))
        task_id = path.name.split("--")[0]
        baseline = subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()
        outcomes = []
        for target in ("path", "cli", "mcp"):
            with self.subTest(target=target):
                if target == "mcp":
                    result = asyncio.run(
                        create_server(self.root).call_tool("renumber", {"path": task_id})
                    )
                    assert isinstance(result, CallToolResult)
                    assert not result.is_error
                else:
                    self.run_cli("renumber", str(path) if target == "path" else task_id)
                new = self.root / "chitty/tasks/TASK-2--p0.md"
                assert not path.exists()
                outcomes.append(
                    (
                        re.sub(
                            r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ(?= test-agent: renumbered)",
                            "<timestamp>",
                            new.read_text(),
                        ),
                        subprocess.check_output(
                            ["git", "log", "-1", "--format=%s"], text=True
                        ).strip(),
                    )
                )
                subprocess.run(
                    ["git", "reset", "--hard", baseline], check=True, capture_output=True
                )
        assert outcomes[0] == outcomes[1]
        assert outcomes[0] == outcomes[2]


class TestRenumberAll(SharedIdFixture):
    def test_shared_and_provisional(self):
        self.make_shared_id()
        for name, timestamp in (
            ("first", "2020-01-02T00:00:00Z"),
            ("second", "2020-01-01T00:00:00Z"),
        ):
            path = self.tasks / f"TASK-24--{name}.md"
            path.write_text(
                re.sub(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ", timestamp, path.read_text(), count=1)
            )
        provisional = Path(self.json("add", "Provisional", "-d", "Description.")["path"])
        provisional.write_text(
            provisional.read_text().replace("status: todo\n", "status: todo\nprovisional: true\n")
        )
        result = self.run_cli("renumber")
        lines = result.stdout.splitlines()
        assert lines[:2] == [
            f"renumbered TASK-24 -> TASK-26 {self.tasks / 'TASK-26--first.md'}",
            f"renumbered TASK-25 -> TASK-27 {self.tasks / 'TASK-27--provisional.md'}",
        ]
        assert lines[2:] == [
            f"check reference to TASK-24 in TASK-3 {self.tasks / 'TASK-3--dependent.md'}",
            f"check reference to TASK-24 in TASK-4 {self.tasks / 'TASK-4--child.md'}",
        ]
        assert (self.tasks / "TASK-24--second.md").exists()
        self.run_cli("check")

    def test_stale_branch_does_not_touch_shared_files(self):
        self.make_shared_id()
        self.git("init", "-b", "main")
        self.git(
            "-c",
            "user.name=Test",
            "-c",
            "user.email=test@example.com",
            "commit",
            "--allow-empty",
            "-m",
            "base",
        )
        self.git("branch", "feature")
        self.git(
            "-c",
            "user.name=Test",
            "-c",
            "user.email=test@example.com",
            "commit",
            "--allow-empty",
            "-m",
            "advance",
        )
        self.git("switch", "feature")
        before = {path: path.read_bytes() for path in self.tasks.rglob("*.md")}
        result = self.run_cli("renumber")
        assert result.stderr.strip() == "rebase onto main first; nothing changed"
        assert before == {path: path.read_bytes() for path in self.tasks.rglob("*.md")}

    def git(self, *args):
        subprocess.run(["git", *args], cwd=self.root, check=True, capture_output=True)

    def test_branch_containing_main_renumbers_shared_files(self):
        self.make_shared_id()
        self.git("init", "-b", "main")
        self.git(
            "-c",
            "user.name=Test",
            "-c",
            "user.email=test@example.com",
            "commit",
            "--allow-empty",
            "-m",
            "base",
        )
        self.git("switch", "-c", "feature")
        result = self.run_cli("renumber")
        assert "renumbered TASK-24 -> TASK-" in result.stdout
        assert " -> TASK-25 " in result.stdout
        self.run_cli("check")


class TestRenumberUnique(CliTestCase):
    def test_bare_id_selects_archived_ticket_even_if_a_file_has_that_name(self):
        task = self.json("add", "Archived", "-d", "Description.")
        path = Path(task["path"])
        archive = path.parent / "archive"
        archive.mkdir()
        path.rename(archive / path.name)
        (self.root / "1").write_text("not a ticket")
        self.run_cli("renumber", "1")
        assert (archive / "TASK-2--archived.md").exists()
        assert (self.root / "1").read_text() == "not a ticket"

    def test_rewrites_references_for_numbered_and_provisional_tickets(self):
        for provisional in (False, True):
            with self.subTest(provisional=provisional):
                target = self.json("add", f"Target {provisional}", "-d", "Description.")
                old = target["id"]
                self.run_cli("add", f"Uses {provisional}", "-d", f"See {old}.", "--depends-on", old)
                path = Path(target["path"])
                if provisional:
                    path.write_text(
                        path.read_text().replace(
                            "status: todo\n", "status: todo\nprovisional: true\n"
                        )
                    )
                result = self.json("renumber", str(path))
                new = result["task"]["id"]
                assert new == f"TASK-{int(old.split('-')[1]) + 2}"
                assert result["task"]["moved_from"] == old
                assert not result["task"].get("provisional")
                assert result["references"] == []
                uses = self.json("show", f"TASK-{int(old.split('-')[1]) + 1}")
                assert uses["depends_on"] == [new]
                assert new in uses["description"]
                assert old not in uses["description"]
                self.run_cli("check")

    def test_rewrites_epic_labels_naming_the_renumbered_ticket(self):
        for provisional in (False, True):
            with self.subTest(provisional=provisional):
                target = self.json("add", f"Epic {provisional}", "-d", "Description.")
                old = target["id"]
                child = self.json(
                    "add",
                    f"Child {provisional}",
                    "-d",
                    "Description.",
                    "--label",
                    f"epic:{old}",
                    "--label",
                    "epic:other",
                )
                path = Path(target["path"])
                if provisional:
                    path.write_text(
                        path.read_text().replace(
                            "status: todo\n", "status: todo\nprovisional: true\n"
                        )
                    )
                new = self.json("renumber", str(path))["task"]["id"]
                assert self.json("show", child["id"])["labels"] == [f"epic:{new}", "epic:other"]
                self.run_cli("check")

    def test_refuses_unique_ticket_in_random_id_context(self):
        config = self.root / "chitty.toml"
        config.write_text(
            config.read_text().replace("[contexts.tasks]", "[contexts.tasks]\nrandom_ids = true")
        )
        target = self.json("add", "Target", "-d", "Description.")
        path = Path(target["path"])
        before = path.read_bytes()
        result = self.run_cli("renumber", str(path), exit_code=1)
        assert "random-ID context" in result.stderr
        assert path.read_bytes() == before


class TestMoveReportsTheMovedTask(CliTestCase):
    def test_move_reports_the_moved_task_not_the_last_one_rewritten(self):
        self.run_cli("add", "Moved one", "-c", "human", "-d", "Description.")
        self.run_cli("add", "Zzz other", "-c", "human", "-d", "Description.")
        moved = self.json("move", "HUMAN-1", "tasks")
        assert (moved["id"], moved["title"]) == ("TASK-1", "Moved one")
