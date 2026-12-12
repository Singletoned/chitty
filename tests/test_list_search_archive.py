import shutil

from hypothesis import given
from hypothesis import strategies as st

from chitty.mcp import list_ as mcp_list
from chitty.model import STATUSES
from tests.conftest import CliRepo
from tests.support import ticket_file

ARCHIVABLE = tuple(status for status in STATUSES if status != "dropped")
TEXT = st.text(alphabet="abcXYZ ", max_size=8)


@given(
    search=TEXT,
    statuses=st.sets(st.sampled_from(ARCHIVABLE), min_size=1),
    extras=st.lists(st.tuples(TEXT, st.sampled_from(ARCHIVABLE), st.booleans()), max_size=4),
)
def test_search_matches_active_and_archived(cli: CliRepo, search, statuses, extras):
    shutil.rmtree(cli.root / "chitty", ignore_errors=True)
    chosen = min(statuses)
    cases = [(f"Match {search} end", chosen, False), (f"Match {search} end", chosen, True)]
    cases += [(f"Title {title} end", status, archived) for title, status, archived in extras]
    expected = set()
    for number, (title, status, archived) in enumerate(cases, 1):
        task_id = f"TASK-{number}"
        ticket_file(cli.root, "tasks", task_id, "◆", title=title, status=status)
        if archived:
            cli.run("archive", task_id)
        if status in statuses and search.lower() in title.lower():
            expected.add(task_id)
    options = [item for status in sorted(statuses) for item in ("-s", status)]
    actual = cli.json("list", "--search", search, *options)
    assert {task["id"] for task in actual} == expected
    assert {task["id"] for task in mcp_list(status=list(statuses), search=search)} == expected


def test_all_without_search_omits_archived(cli: CliRepo):
    ticket_file(cli.root, "tasks", "TASK-1", title="Archived", status="done")
    ticket_file(cli.root, "tasks", "TASK-2", title="Active", status="done")
    cli.run("archive", "TASK-1")
    assert {task["id"] for task in cli.json("list", "--all")} == {"TASK-2"}
    assert {task["id"] for task in mcp_list(all=True)} == {"TASK-2"}


def test_blockers_search_skips_archived(cli: CliRepo):
    ticket_file(cli.root, "tasks", "TASK-1", title="Needle", status="done")
    cli.run("archive", "TASK-1")
    result = cli.run("list", "--blockers", "--all", "--search", "Needle")
    assert "TASK-1" not in result.stdout
