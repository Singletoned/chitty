import subprocess

from tests.conftest import CliRepo


def seed_blockers(cli: CliRepo, tickets):
    git(cli, "init", "--quiet", "-b", "main")
    git(cli, "config", "user.email", "test@example.com")
    git(cli, "config", "user.name", "Test")
    for title, status, priority, dependencies in tickets:
        cli.run("add", "-s", "todo", title, "-d", "Description.")
    git(cli, "add", ".")
    git(cli, "commit", "--quiet", "-m", "seed tickets")
    for number, (title, status, priority, dependencies) in enumerate(tickets, 1):
        path = cli.root / f"chitty/tasks/TASK-{number}--{title.lower().replace(' ', '-')}.md"
        text = path.read_text().replace("status: todo", f"status: {status}")
        if priority:
            text = text.replace("created:", f"priority: {priority}\ncreated:")
        if dependencies:
            refs = "".join(f"  - TASK-{ref}\n" for ref in dependencies)
            text = text.replace("created:", f"depends_on:\n{refs}created:")
        path.write_text(text)


def test_blockers_option_lists_chain_ends(cli: CliRepo):
    """`chitty list --blockers` lists only the tickets at the end of a dependency
    chain with everything they hold up, so people see what to unblock first.
    """
    seed_blockers(
        cli,
        [
            ("First", "planning", None, []),
            ("Second", "todo", None, [1]),
            ("Third", "todo", None, [2]),
            ("Fourth", "todo", None, [2]),
        ],
    )
    assert (
        cli.run("list", "--blockers").stdout
        == "TASK-1 [planning] First | holds up 3: TASK-2, TASK-3, TASK-4\n"
    )


def test_blockers_option_order_and_json(cli: CliRepo):
    """`--blockers` rows come in ID order in text and JSON, with priority and the
    tickets each holds up.
    """
    seed_blockers(
        cli,
        [
            ("Low", "planning", "low", []),
            ("High dependent", "todo", "high", [1]),
            ("Medium", "planning", "medium", []),
            ("Dependent four", "todo", None, [3]),
            ("Dependent five", "todo", None, [3]),
        ],
    )
    rows = cli.json("list", "--blockers")
    assert rows == [
        {
            "id": "TASK-1",
            "status": "planning",
            "title": "Low",
            "priority": "low",
            "holds_up": ["TASK-2"],
        },
        {
            "id": "TASK-3",
            "status": "planning",
            "title": "Medium",
            "priority": "medium",
            "holds_up": ["TASK-4", "TASK-5"],
        },
    ]
    assert [line.split()[0] for line in cli.run("list", "--blockers").stdout.splitlines()] == [
        "TASK-1",
        "TASK-3",
    ]


def test_blockers_option_respects_filters(cli: CliRepo):
    """`--blockers` honours status and search filters."""
    seed_blockers(
        cli,
        [
            ("Planning", "planning", None, []),
            ("Dependent", "todo", None, [1]),
            ("Owned", "doing", None, []),
            ("Other dependent", "todo", None, [3]),
        ],
    )
    assert (
        cli.run("list", "--blockers", "-s", "planning").stdout
        == "TASK-1 [planning] Planning | holds up 1: TASK-2\n"
    )
    assert cli.json("list", "--blockers", "--search", "missing") == []


def seed_list_blocker_fixture(cli: CliRepo):
    git(cli, "init", "--quiet", "-b", "main")
    git(cli, "config", "user.email", "test@example.com")
    git(cli, "config", "user.name", "Test")
    tickets = [
        ("Blocker one", "planning", None),
        ("Dependent two", "todo", None),
        ("Dependent three", "planning", None),
        ("Done four", "done", None),
        ("No dependent five", "planning", None),
        ("Owned six", "doing", "agent"),
        ("Dependent seven", "todo", None),
        ("Backlog eight", "backlog", None),
        ("Blocked nine", "blocked", None),
    ]
    for title, status, owner in tickets:
        command = ["add", title, "-d", "Description.", "-s", "todo"]
        if owner:
            command.extend(("--owner", owner))
        cli.run(*command)
    git(cli, "add", ".")
    git(cli, "commit", "--quiet", "-m", "seed list blocker fixture")
    dependencies = {2: [1], 3: [1, 2], 4: [5], 7: [6], 8: [9]}
    for number, (title, status, _) in enumerate(tickets, 1):
        path = cli.root / f"chitty/tasks/TASK-{number}--{title.lower().replace(' ', '-')}.md"
        text = path.read_text().replace("status: todo", f"status: {status}")
        if number in dependencies:
            refs = "".join(f"  - TASK-{ref}\n" for ref in dependencies[number])
            text = text.replace("created:", f"depends_on:\n{refs}created:")
        path.write_text(text)
    git(cli, "add", ".")
    git(cli, "commit", "--quiet", "-m", "add blocker fixture relationships")


def test_blockers_are_visible_across_list_filters(cli: CliRepo):
    """`chitty list` marks tickets that hold others up with 🚧 under any filter,
    so blockers stand out in the normal view.
    """
    seed_list_blocker_fixture(cli)
    lines = cli.run("list", "--all").stdout.splitlines()
    expected = [
        "TASK-8  💤 bklog  🔗      Backlog eight",
        "TASK-1  📝 plnng      🚧  Blocker one",
        "TASK-3  📝 plnng  🔗      Dependent three",
        "TASK-5  📝 plnng          No dependent five",
        "TASK-2  📋 todo   🔗      Dependent two",
        "TASK-7  📋 todo   🔗      Dependent seven",
        "TASK-6  🔨 doing  🔒  🚧  Owned six",
        "TASK-9  ⛔ blckd      🚧  Blocked nine",
        "TASK-4  ✅ done           Done four",
    ]
    assert lines == expected
    for args in (("list", "-s", "planning"), ("list", "--search", "Blocker one")):
        assert "🚧" in cli.run(*args).stdout
    task = next(item for item in cli.json("list") if item["id"] == "TASK-1")
    assert task["skipped"] is None


def test_no_blocker_cell_without_blockers(cli: CliRepo):
    """`chitty list` adds no blocker column when nothing is blocking."""
    seed_blockers(cli, [("First", "todo", None, []), ("Second", "todo", None, [])])
    assert cli.run("list").stdout.splitlines() == [
        "TASK-1  📋 todo   First",
        "TASK-2  📋 todo   Second",
    ]


def test_blocker_cell_without_marker_cell(cli: CliRepo):
    """The blocker column shows even when no other marker column is needed."""
    seed_blockers(cli, [("First", "todo", None, []), ("Second", "todo", None, [1])])
    lines = cli.run("list", "--search", "First").stdout.splitlines()
    assert lines == ["TASK-1  📋 todo   🚧  First"]


def test_plain_output_shows_blocking_field(cli: CliRepo):
    """Non-terminal `chitty list` output spells out `blocking`, so scripts and agents
    see it without the emoji.
    """
    from unittest.mock import patch

    seed_list_blocker_fixture(cli)
    with patch("chitty.cli._terminal_columns", return_value=None):
        lines = cli.run("list", "--all").stdout.splitlines()
    assert (
        "TASK-6 Owned six | held by agent: not in agent_commands | blocking | labels: @agent"
        in lines
    )
    assert "TASK-1 Blocker one | blocking" in lines


def git(cli: CliRepo, *args: str) -> None:
    subprocess.run(["git", *args], cwd=cli.root, check=True, capture_output=True, text=True)
