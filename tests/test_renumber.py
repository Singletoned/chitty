import asyncio
import re
import subprocess
from pathlib import Path

import pytest
from mcp_types import CallToolResult

from chitty.mcp import create_server
from tests.conftest import CliRepo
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
    """Renumbering one file of a shared ID changes only that file and lists the references to the
    old ID, since Chitty cannot tell which ticket they meant.
    """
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
    """`renumber` refuses a path that is not a ticket file in a context, and changes nothing."""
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
    """A shared or unknown ID is refused with a clear error and no changes, so the caller must pick
    the file by path.
    """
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
    """`renumber` accepts an archived ticket's path relative to the working directory, as a shell
    user would type it.
    """
    archive = tasks / "archive"
    archive.mkdir()
    (tasks / "TASK-24--second.md").rename(archive / "TASK-24--second.md")
    monkeypatch.chdir(archive)

    cli.run("renumber", "TASK-24--second.md")

    assert "moved_from: TASK-24\n" in (archive / "TASK-25--second.md").read_text()
    assert (tasks / "TASK-24--first.md").exists()
    cli.run("check")


def test_mcp_tool_matches_the_cli_json(cli: CliRepo, tasks: Path):
    """The MCP `renumber` tool returns the same ticket and references as the CLI, so the two front
    ends cannot drift.
    """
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
    """`renumber --json` lists each reference to the old ID with its ticket path, so a script can
    fix them.
    """
    data = cli.json("renumber", str(tasks / "TASK-24--first.md"))
    assert data["task"]["id"] == "TASK-25"
    assert data["references"] == [
        {"id": "TASK-3", "path": str(tasks / "TASK-3--dependent.md")},
        {"id": "TASK-4", "path": str(tasks / "TASK-4--child.md")},
    ]


@pytest.mark.usefixtures("tasks")
def test_help(cli: CliRepo):
    """`renumber --help` explains that it takes an ID or path and rewrites references for a unique
    ID.
    """
    help_text = cli.run("renumber", "--help").stdout
    assert "TICKET (ID or path)" in help_text
    assert "A unique ID is renumbered" in help_text
    assert "its references are rewritten" in help_text


def test_cli_and_mcp_ids_match_path(cli: CliRepo, subtests: pytest.Subtests):
    """Renumbering by path, by CLI ID or through MCP gives the same file and commit message, so no
    front end diverges.
    """
    build_provisional_repo(cli.root, 1)
    subprocess.run(["git", "switch", "-c", "renumber-test"], check=True, capture_output=True)
    path = next((cli.root / "chitty/tasks").glob("TASK-*--p0.md"))
    task_id = path.name.split("--")[0]
    baseline = subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()
    outcomes = []
    for target in ("path", "cli", "mcp"):
        with subtests.test(target=target):
            if target == "mcp":
                result = asyncio.run(
                    create_server(cli.root).call_tool("renumber", {"path": task_id})
                )
                assert isinstance(result, CallToolResult)
                assert not result.is_error
            else:
                cli.run("renumber", str(path) if target == "path" else task_id)
            new = cli.root / "chitty/tasks/TASK-2--p0.md"
            assert not path.exists()
            outcomes.append(
                (
                    re.sub(
                        r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ(?= test-agent: renumbered)",
                        "<timestamp>",
                        new.read_text(),
                    ),
                    subprocess.check_output(["git", "log", "-1", "--format=%s"], text=True).strip(),
                )
            )
            subprocess.run(["git", "reset", "--hard", baseline], check=True, capture_output=True)
    assert outcomes[0] == outcomes[1]
    assert outcomes[0] == outcomes[2]


def test_shared_and_provisional(cli: CliRepo):
    """Bare `renumber` gives the newer file of a shared ID and each provisional ticket fresh
    numbers, keeping the older file on the old ID.
    """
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
    """Bare `renumber` on a branch behind `main` refuses and changes nothing, so it cannot pick
    numbers `main` already used.
    """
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
    """Bare `renumber` on a branch that contains `main` fixes shared IDs, since its numbers cannot
    clash with `main`.
    """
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


def test_bare_id_selects_archived_ticket_even_if_a_file_has_that_name(cli: CliRepo):
    """A bare number names a ticket, even an archived one, and never a same-named file in the
    working directory.
    """
    task = cli.json("add", "Archived", "-d", "Description.")
    path = Path(task["path"])
    archive = path.parent / "archive"
    archive.mkdir()
    path.rename(archive / path.name)
    (cli.root / "1").write_text("not a ticket")
    cli.run("renumber", "1")
    assert (archive / "TASK-2--archived.md").exists()
    assert (cli.root / "1").read_text() == "not a ticket"


def test_rewrites_references_for_numbered_and_provisional_tickets(
    cli: CliRepo, subtests: pytest.Subtests
):
    """Renumbering a unique ticket rewrites links and mentions elsewhere and records `moved_from`,
    so nothing points at the old ID.
    """
    for provisional in (False, True):
        with subtests.test(provisional=provisional):
            target = cli.json("add", f"Target {provisional}", "-d", "Description.")
            old = target["id"]
            cli.run("add", f"Uses {provisional}", "-d", f"See {old}.", "--depends-on", old)
            path = Path(target["path"])
            if provisional:
                path.write_text(
                    path.read_text().replace("status: todo\n", "status: todo\nprovisional: true\n")
                )
            result = cli.json("renumber", str(path))
            new = result["task"]["id"]
            assert new == f"TASK-{int(old.split('-')[1]) + 2}"
            assert result["task"]["moved_from"] == old
            assert not result["task"].get("provisional")
            assert result["references"] == []
            uses = cli.json("show", f"TASK-{int(old.split('-')[1]) + 1}")
            assert uses["depends_on"] == [new]
            assert new in uses["description"]
            assert old not in uses["description"]
            cli.run("check")


def test_rewrites_epic_labels_naming_the_renumbered_ticket(cli: CliRepo, subtests: pytest.Subtests):
    """Renumbering an epic rewrites `epic:` labels that name it and leaves other epic labels alone,
    so children stay grouped.
    """
    for provisional in (False, True):
        with subtests.test(provisional=provisional):
            target = cli.json("add", f"Epic {provisional}", "-d", "Description.")
            old = target["id"]
            child = cli.json(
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
                    path.read_text().replace("status: todo\n", "status: todo\nprovisional: true\n")
                )
            new = cli.json("renumber", str(path))["task"]["id"]
            assert cli.json("show", child["id"])["labels"] == [f"epic:{new}", "epic:other"]
            cli.run("check")


def test_refuses_unique_ticket_in_random_id_context(cli: CliRepo):
    """`renumber` refuses a unique ticket in a random-ID context, where its ID cannot clash and
    needs no change.
    """
    config = cli.root / "chitty.toml"
    config.write_text(
        config.read_text().replace("[contexts.tasks]", "[contexts.tasks]\nrandom_ids = true")
    )
    target = cli.json("add", "Target", "-d", "Description.")
    path = Path(target["path"])
    before = path.read_bytes()
    result = cli.run("renumber", str(path), exit_code=1)
    assert "random-ID context" in result.stderr
    assert path.read_bytes() == before


def test_move_reports_the_moved_task_not_the_last_one_rewritten(cli: CliRepo):
    """`move` reports the ticket it moved, not the last ticket whose references it rewrote."""
    cli.run("add", "Moved one", "-c", "human", "-d", "Description.")
    cli.run("add", "Zzz other", "-c", "human", "-d", "Description.")
    moved = cli.json("move", "HUMAN-1", "tasks")
    assert (moved["id"], moved["title"]) == ("TASK-1", "Moved one")
