from chitty.model import parse
from tests.conftest import CliRepo
from tests.test_statuses_planning import call


def test_planned_ticket_waits_for_approval(cli: CliRepo):
    """A `to-approve` ticket is listed but never picked by `chitty next` until a person moves
    it to `todo`, through the CLI or MCP.
    """
    for index, via_mcp in enumerate((False, True), start=1):
        cli.run("add", f"Plan {index}", "-s", "planning", "-d", "x", "--ac", "Works")
        task_id = f"TASK-{index}"
        if via_mcp:
            call("edit", id=task_id, status="to-approve")
        else:
            cli.run("edit", task_id, "-s", "to-approve")
        assert "🛂 apprv" in cli.run("list").stdout
        assert task_id in [task["id"] for task in call("list")]
        assert "no next ticket" in cli.run("next", exit_code=3).stderr
        if via_mcp:
            call("edit", id=task_id, status="todo")
        else:
            cli.run("edit", task_id, "-s", "todo")
        assert cli.json("show", task_id)["status"] == "todo"
        cli.run("edit", task_id, "-s", "planning")


def test_move_to_approve_is_checked_like_todo(cli: CliRepo):
    """Moving to `to-approve` gives the same size and cold-read warnings as `todo`,
    so the approver sees them before approving.
    """
    cli.run("add", "Oversized", "-s", "planning", "-d", "word " * 501)
    path = cli.root / "chitty/tasks/TASK-1--oversized.md"
    task = parse(path.read_text()).with_section("Notes", "word " * 201)
    task = task.with_section(
        "History", "\n".join(["- 2026-01-01T00:00:00Z a planning → cold-read"] * 3)
    )
    path.write_text(task.render())
    approve = cli.run("edit", "TASK-1", "-s", "to-approve").stdout
    cli.run("edit", "TASK-1", "-s", "planning")
    todo = cli.run("edit", "TASK-1", "-s", "todo").stdout
    for warning in ("specification has", "notes have", "cold reads;"):
        assert warning in approve
        assert warning in todo
