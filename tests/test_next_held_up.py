from tests.conftest import CliRepo


def test_low_blocker_of_high_ticket_comes_first(cli: CliRepo):
    """`chitty next` picks a low-priority ticket first when a high-priority ticket waits on it, so
    blockers of urgent work go first.
    """
    cli.json("add", "-s", "todo", "Low", "-d", "Description.", "--priority", "low")
    cli.json("add", "-s", "todo", "Medium", "-d", "Description.", "--priority", "medium")
    cli.json(
        "add",
        "High",
        "-d",
        "Description.",
        "-s",
        "planning",
        "--priority",
        "high",
        "--depends-on",
        "TASK-1",
    )
    result = cli.run("next")
    assert result.stdout == "work TASK-1\n"
    cli.json("edit", "TASK-3", "--rm-depends-on", "TASK-1")
    result = cli.run("next")
    assert result.stdout == "work TASK-2\n"
