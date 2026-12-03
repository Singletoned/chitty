from unittest import mock

import pytest

from chitty.ids import TaskId
from chitty.model import STATUSES, parse
from chitty.store import Repo
from tests.conftest import CliRepo
from tests.support import CONFIG
from tests.test_backlog_context import BACKLOG


class DroppedStatusRepo(CliRepo):
    def add_ticket(self, title: str):
        self.run("add", title, "-d", "x")
        return next((self.root / "chitty" / "tasks").glob(f"TASK-*--{title.lower()}.md"))


@pytest.fixture
def dropped_status(cli: CliRepo) -> DroppedStatusRepo:
    case = DroppedStatusRepo(cli.tmp, cli.root, cli.config_home)
    return case


def test_add_dropped_is_refused(dropped_status: DroppedStatusRepo, subtests: pytest.Subtests):
    """`chitty add -s dropped` is refused with advice and writes nothing,
    so every dropped ticket records why through `edit --summary`.
    """
    config = dropped_status.root / "chitty.toml"
    config.write_text(config.read_text() + BACKLOG)
    for context, args in (("tasks", ("T", "-d", "x")), ("backlog", ("Idea",))):
        with subtests.test(context=context):
            config.write_text(
                config.read_text().replace(
                    'default_context = "tasks"', f'default_context = "{context}"'
                )
            )
            before = {
                p: p.read_bytes()
                for p in (dropped_status.root / "chitty").rglob("*")
                if p.is_file()
            }
            result = dropped_status.run("add", *args, "-s", "dropped", exit_code=1)
            assert (
                "create the ticket, then drop it with chitty edit -s dropped --summary"
                in result.stderr
            )
            after = {
                p: p.read_bytes()
                for p in (dropped_status.root / "chitty").rglob("*")
                if p.is_file()
            }
            assert before == after


def test_backlog_ticket_cannot_be_dropped(dropped_status: DroppedStatusRepo):
    """Dropping a backlog item is refused with a hint to move it to tasks first,
    since only tickets carry the dropped status.
    """
    config = dropped_status.root / "chitty.toml"
    config.write_text(config.read_text() + BACKLOG)
    config.write_text(
        config.read_text().replace('default_context = "tasks"', 'default_context = "backlog"')
    )
    with mock.patch("chitty.store._random_number", return_value=48213907):
        dropped_status.run("add", "Idea")
    path = dropped_status.root / "chitty/backlog/BACKLOG-48213907--idea.md"
    before = path.read_bytes()
    result = dropped_status.run(
        "edit", "BACKLOG-48213907", "-s", "dropped", "--summary", "x", exit_code=1
    )
    assert "chitty move BACKLOG-48213907 tasks" in result.stderr
    assert path.read_bytes() == before


def test_edit_to_dropped(dropped_status: DroppedStatusRepo, subtests: pytest.Subtests):
    """Any unfinished status can move to `dropped` with a summary saying why."""
    path = dropped_status.add_ticket("Alpha")
    original = path.read_text()
    for status in (
        "backlog",
        "to-plan",
        "planning",
        "cold-read",
        "todo",
        "doing",
        "blocked",
        "error",
        "review",
    ):
        with subtests.test(status=status):
            path.write_text(original.replace("status: todo\n", f"status: {status}\n"))
            dropped_status.run(
                "edit", "TASK-1", "-s", "dropped", "--summary", "Superseded by TASK-2."
            )
            task = parse(path.read_text())
            assert task.frontmatter.status == "dropped"
            assert (task.section("Summary") or "").strip() == "Superseded by TASK-2."


def test_done_cannot_be_dropped(dropped_status: DroppedStatusRepo):
    """A `done` ticket cannot be dropped, so finished work is never relabelled as abandoned."""
    path = dropped_status.add_ticket("Alpha")
    path.write_text(path.read_text().replace("status: todo\n", "status: done\n"))
    before = path.read_bytes()
    result = dropped_status.run(
        "edit", "TASK-1", "-s", "dropped", "--summary", "reason", exit_code=1
    )
    assert "TASK-1 is done; it cannot be dropped" in result.output
    assert path.read_bytes() == before


def test_dropping_requires_summary(dropped_status: DroppedStatusRepo, subtests: pytest.Subtests):
    """A dropped ticket must keep a non-blank summary, whether being dropped or edited later,
    so the reason is never lost.
    """
    path = dropped_status.add_ticket("Alpha")
    original = path.read_text()
    cases = (
        ("todo", None, ("-s", "dropped")),
        ("todo", "reason", ("-s", "dropped", "--summary", "")),
        ("todo", None, ("-s", "dropped", "--summary", "   ")),
        ("dropped", "reason", ("--summary", "")),
        ("dropped", "\n\n", ("--note", "x")),
        ("dropped", None, ("--note", "x")),
    )
    for status, summary, args in cases:
        with subtests.test(status=status, summary=summary, args=args):
            text = original.replace("status: todo\n", f"status: {status}\n")
            if summary is not None:
                text = text.replace("## History", f"## Summary\n\n{summary}\n\n## History")
            path.write_text(text)
            before = path.read_bytes()
            result = dropped_status.run("edit", "TASK-1", *args, exit_code=1)
            assert "dropping TASK-1 needs a --summary saying why" in result.output
            assert path.read_bytes() == before


def test_existing_summary_allows_drop(dropped_status: DroppedStatusRepo):
    """A summary written earlier is enough to drop a ticket without repeating it."""
    path = dropped_status.add_ticket("Alpha")
    dropped_status.run("edit", "TASK-1", "--summary", "reason")
    dropped_status.run("edit", "TASK-1", "-s", "dropped")
    assert parse(path.read_text()).frontmatter.status == "dropped"


def test_edit_from_dropped_to_todo(dropped_status: DroppedStatusRepo):
    """A dropped ticket can be revived to `todo`."""
    path = dropped_status.add_ticket("Alpha")
    path.write_text(path.read_text().replace("status: todo\n", "status: dropped\n"))
    dropped_status.run("edit", "TASK-1", "-s", "todo")
    assert "status: todo\n" in path.read_text()


def test_list_dropped(dropped_status: DroppedStatusRepo):
    """`chitty list` hides dropped tickets by default but shows them, marked, when asked."""
    path = dropped_status.add_ticket("Alpha")
    path.write_text(path.read_text().replace("status: todo\n", "status: dropped\n"))
    assert "TASK-1" not in dropped_status.run("list").stdout
    listed = dropped_status.run("list", "-s", "dropped").stdout
    assert "TASK-1" in listed
    assert "🚫" in listed
    assert "drop" in listed


def test_archive_dropped_refused_in_both_modes(
    dropped_status: DroppedStatusRepo, subtests: pytest.Subtests
):
    """Archiving a dropped ticket is refused in delete and move modes,
    so dropped tickets stay visible.
    """
    path = dropped_status.add_ticket("Alpha")
    path.write_text(path.read_text().replace("status: todo\n", "status: dropped\n"))
    original = path.read_bytes()
    for mode in ("delete", "move"):
        with subtests.test(mode=mode):
            (dropped_status.root / "chitty.toml").write_text(f'archive = "{mode}"\n' + CONFIG)
            result = dropped_status.run("archive", "TASK-1", exit_code=1)
            assert (
                "TASK-1 is dropped; dropped tickets are kept visible and cannot be archived"
                in result.stderr
            )
            assert path.read_bytes() == original


def test_restore_previously_archived_dropped_ticket(dropped_status: DroppedStatusRepo):
    """A dropped ticket archived before the rule can still be restored."""
    path = dropped_status.add_ticket("Alpha")
    dropped_status.run("archive", "TASK-1")
    archived = dropped_status.root / "chitty" / "tasks" / "archive" / path.name
    archived.write_text(archived.read_text().replace("status: todo\n", "status: dropped\n"))
    Repo.open(dropped_status.root).restore(TaskId("TASK", 1))
    assert "status: dropped\n" in path.read_text()


def test_status_round_trip(dropped_status: DroppedStatusRepo, subtests: pytest.Subtests):
    """Every status, `dropped` included, parses and renders back to the same text."""
    path = dropped_status.add_ticket("Alpha")
    original = path.read_text()
    for status in ("dropped", *STATUSES):
        with subtests.test(status=status):
            text = original.replace("status: todo\n", f"status: {status}\n")
            assert parse(text).render() == text


def test_show_names_dropped_dependency(dropped_status: DroppedStatusRepo):
    """`chitty show` names a dropped dependency, so the person sees why a ticket waits."""
    first = dropped_status.add_ticket("Alpha")
    first.write_text(first.read_text().replace("status: todo\n", "status: dropped\n"))
    second = dropped_status.add_ticket("Beta")
    second.write_text(second.read_text().replace("created:", "depends_on: [TASK-1]\ncreated:"))
    assert "dependencies: 🔗 waits on TASK-1 (dropped)" in dropped_status.run("show", "2").stdout


def test_dropped_dependency_remains_unmet(dropped_status: DroppedStatusRepo):
    """A dropped dependency stays unmet, so `chitty next` never starts work that needed it."""
    first = dropped_status.add_ticket("Alpha")
    first.write_text(first.read_text().replace("status: todo\n", "status: dropped\n"))
    second = dropped_status.add_ticket("Beta")
    second.write_text(second.read_text().replace("created:", "depends_on: [TASK-1]\ncreated:"))
    dropped_status.add_ticket("Gamma")
    assert dropped_status.run("next", "--mode", "work").stdout == "work TASK-3\n"
