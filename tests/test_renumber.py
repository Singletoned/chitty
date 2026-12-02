import asyncio
import re
import subprocess
from pathlib import Path

import pytest
from mcp_types import CallToolResult

from chitty.mcp import create_server
from tests.conftest import CliRepo
from tests.test_cli import CliTestCase
from tests.test_renumber_provisional import build_provisional_repo


def make_shared_id(cli: CliRepo) -> Path:
    tasks = cli.root / "chitty/tasks"
    for title in ("First", "Second"):
        cli.run("add", title, "-d", "Description.")
    cli.run("add", "Dependent", "-d", "Description.", "--depends-on", "1")
    cli.run("add", "Child", "-d", "Description.")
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
    return tasks


@pytest.fixture
def tasks(cli: CliRepo) -> Path:
    return make_shared_id(cli)


def snapshot(root: Path) -> dict[Path, bytes]:
    return {path: path.read_bytes() for path in root.rglob("*") if path.is_file()}


def run_git(root: Path, *args: str) -> None:
    subprocess.run(["git", *args], cwd=root, check=True, capture_output=True)


def test_renumbers_only_that_file_and_lists_references(cli: CliRepo, tasks: Path):
    assert "used by more than one file" in cli.run("check", exit_code=1).stdout
    before = snapshot(cli.root)

    result = cli.run("renumber", "chitty/tasks/TASK-24--second.md")

    renumbered = tasks / "TASK-25--second.md"
    assert not (tasks / "TASK-24--second.md").exists()
    assert "moved_from: TASK-24\n" in renumbered.read_text()
    assert f"renumbered TASK-25 {renumbered}" in result.stdout
    for name in ("TASK-24--first.md", "TASK-3--dependent.md", "TASK-4--child.md"):
        path = tasks / name
        assert path.read_bytes() == before[path], name
    references = [line for line in result.stdout.splitlines() if line.startswith("check")]
    assert references == [
        f"check reference to TASK-24 in TASK-3 {tasks / 'TASK-3--dependent.md'}",
        f"check reference to TASK-24 in TASK-4 {tasks / 'TASK-4--child.md'}",
    ]
    cli.run("check")
    assert cli.json("show", "25")["moved_from"] == "TASK-24"


def test_refuses_without_changing_anything(cli: CliRepo, tasks: Path, subtests: pytest.Subtests):
    before = snapshot(cli.root)
    cases = (
        ("chitty.toml", "not a task file in a context"),
        ("chitty/tasks/TASK-99--missing.md", "not a task file in a context"),
    )
    for path, message in cases:
        with subtests.test(path):
            assert message in cli.run("renumber", path, exit_code=1).stderr
            assert snapshot(cli.root) == before


@pytest.mark.usefixtures("tasks")
def test_id_errors_leave_files_unchanged(cli: CliRepo):
    before = snapshot(cli.root)
    result = cli.run("renumber", "TASK-24", exit_code=1)
    assert "TASK-24 is used by more than one file" in result.stderr
    assert snapshot(cli.root) == before
    result = cli.run("renumber", "TASK-999", exit_code=1)
    assert result.stderr.strip() == "Error: no task TASK-999"
    assert snapshot(cli.root) == before


def test_accepts_an_archived_path_relative_to_the_working_directory(
    cli: CliRepo, tasks: Path, monkeypatch: pytest.MonkeyPatch
):
    archive = tasks / "archive"
    archive.mkdir()
    (tasks / "TASK-24--second.md").rename(archive / "TASK-24--second.md")
    monkeypatch.chdir(archive)

    cli.run("renumber", "TASK-24--second.md")

    assert "moved_from: TASK-24\n" in (archive / "TASK-25--second.md").read_text()
    assert (tasks / "TASK-24--first.md").exists()
    cli.run("check")


def test_mcp_tool_matches_the_cli_json(cli: CliRepo, tasks: Path):
    result = asyncio.run(
        create_server(Path.cwd()).call_tool("renumber", {"path": str(tasks / "TASK-24--second.md")})
    )
    assert isinstance(result, CallToolResult)
    content = result.structured_content
    assert content is not None
    shown = cli.json("show", "25")
    shown.pop("running")
    assert shown.pop("dependency_marker") is None
    assert shown.pop("changed_on") == []
    assert content["task"] == shown
    assert [reference["id"] for reference in content["references"]] == ["TASK-3", "TASK-4"]


def test_json_lists_references(cli: CliRepo, tasks: Path):
    data = cli.json("renumber", str(tasks / "TASK-24--first.md"))
    assert data["task"]["id"] == "TASK-25"
    assert data["references"] == [
        {"id": "TASK-3", "path": str(tasks / "TASK-3--dependent.md")},
        {"id": "TASK-4", "path": str(tasks / "TASK-4--child.md")},
    ]


@pytest.mark.usefixtures("tasks")
def test_help(cli: CliRepo):
    help_text = cli.run("renumber", "--help").stdout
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


def test_shared_and_provisional(cli: CliRepo):
    tasks = make_shared_id(cli)
    for name, timestamp in (
        ("first", "2020-01-02T00:00:00Z"),
        ("second", "2020-01-01T00:00:00Z"),
    ):
        path = tasks / f"TASK-24--{name}.md"
        path.write_text(
            re.sub(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ", timestamp, path.read_text(), count=1)
        )
    provisional = Path(cli.json("add", "Provisional", "-d", "Description.")["path"])
    provisional.write_text(
        provisional.read_text().replace("status: todo\n", "status: todo\nprovisional: true\n")
    )
    result = cli.run("renumber")
    lines = result.stdout.splitlines()
    assert lines[:2] == [
        f"renumbered TASK-24 -> TASK-26 {tasks / 'TASK-26--first.md'}",
        f"renumbered TASK-25 -> TASK-27 {tasks / 'TASK-27--provisional.md'}",
    ]
    assert lines[2:] == [
        f"check reference to TASK-24 in TASK-3 {tasks / 'TASK-3--dependent.md'}",
        f"check reference to TASK-24 in TASK-4 {tasks / 'TASK-4--child.md'}",
    ]
    assert (tasks / "TASK-24--second.md").exists()
    cli.run("check")


def test_stale_branch_does_not_touch_shared_files(cli: CliRepo):
    tasks = make_shared_id(cli)
    run_git(cli.root, "init", "-b", "main")
    run_git(
        cli.root,
        "-c",
        "user.name=Test",
        "-c",
        "user.email=test@example.com",
        "commit",
        "--allow-empty",
        "-m",
        "base",
    )
    run_git(cli.root, "branch", "feature")
    run_git(
        cli.root,
        "-c",
        "user.name=Test",
        "-c",
        "user.email=test@example.com",
        "commit",
        "--allow-empty",
        "-m",
        "advance",
    )
    run_git(cli.root, "switch", "feature")
    before = {path: path.read_bytes() for path in tasks.rglob("*.md")}
    result = cli.run("renumber")
    assert result.stderr.strip() == "rebase onto main first; nothing changed"
    assert before == {path: path.read_bytes() for path in tasks.rglob("*.md")}


def test_branch_containing_main_renumbers_shared_files(cli: CliRepo):
    make_shared_id(cli)
    run_git(cli.root, "init", "-b", "main")
    run_git(
        cli.root,
        "-c",
        "user.name=Test",
        "-c",
        "user.email=test@example.com",
        "commit",
        "--allow-empty",
        "-m",
        "base",
    )
    run_git(cli.root, "switch", "-c", "feature")
    result = cli.run("renumber")
    assert "renumbered TASK-24 -> TASK-" in result.stdout
    assert " -> TASK-25 " in result.stdout
    cli.run("check")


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
