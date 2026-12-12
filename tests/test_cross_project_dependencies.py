import subprocess

import pytest

from chitty.shared_state import mark_request_pulled, record_request_ticket, send_request
from tests.conftest import CliRepo


def init_git(cli: CliRepo) -> None:
    config = cli.root / "chitty.toml"
    config.write_text(
        config.read_text().replace("autocommit = false", 'autocommit = true\nsetup = "true"')
    )
    subprocess.run(["git", "init", "-q", "-b", "main", str(cli.root)], check=True)
    subprocess.run(["git", "-C", str(cli.root), "config", "user.name", "Test"], check=True)
    subprocess.run(
        ["git", "-C", str(cli.root), "config", "user.email", "test@example.com"], check=True
    )
    subprocess.run(["git", "-C", str(cli.root), "add", "."], check=True)
    subprocess.run(
        [
            "git",
            "-C",
            str(cli.root),
            "-c",
            "user.name=Test",
            "-c",
            "user.email=test@example.com",
            "commit",
            "-qm",
            "init",
        ],
        check=True,
    )


def test_unknown_request(cli: CliRepo):
    init_git(cli)
    result = cli.run("add", "Dependent", "-d", "Description", "--depends-on", "REQ-9", exit_code=1)
    assert "no request REQ-9" in result.output
    cli.run("add", "Dependent", "-d", "Description")
    path = next((cli.root / "chitty/tasks").glob("TASK-1--*.md"))
    path.write_text(path.read_text().replace("status: todo", "status: todo\ndepends_on: [REQ-9]"))
    assert "depends_on REQ-9: no request REQ-9" in cli.run("check", exit_code=1).output
    assert "💔 TASK-1 depends on REQ-9: no request REQ-9" in cli.run("list", "--json").output
    assert "TASK-1" not in cli.run("next", exit_code=3).output
    assert "no request REQ-9" in cli.run("run", "--ticket", "TASK-1", exit_code=1).output


@pytest.mark.parametrize(
    "status",
    [
        "backlog",
        "to-plan",
        "planning",
        "cold-read",
        "to-approve",
        "todo",
        "doing",
        "error",
        "blocked",
        "review",
        "done",
        "dropped",
    ],
)
def test_request_status_mapping(cli: CliRepo, status: str):
    send_request("plinth", "app", "Request", "Description")
    record_request_ticket("REQ-1", "PLINTH-1", status, None)
    cli.run("add", "Dependent", "-d", "Description", "--depends-on", "REQ-1")
    output = cli.run("list", "--json").output
    if status == "done":
        assert "waits on REQ-1" not in output
    elif status == "dropped":
        assert "waits on REQ-1 (dropped)" in output
    else:
        assert "waits on REQ-1" in output
    cli.run("check")


def test_waits_until_request_done(cli: CliRepo):
    from tests.test_requests import setup_projects

    setup_projects(cli)
    init_git(cli)
    output = cli.run("insist", "plinth", "Request", "-d", "Description").output
    assert "REQ-1" in output
    assert "add it with: chitty edit <your ticket> --depends-on REQ-1" in output
    cli.run("add", "Dependent", "-d", "Description")
    cli.run("edit", "TASK-1", "--depends-on", "REQ-1")
    for state in ("waiting", "pulled", "to-plan"):
        if state == "pulled":
            mark_request_pulled("REQ-1", "PLINTH-1")
        elif state == "to-plan":
            record_request_ticket("REQ-1", "PLINTH-1", state, None)
        assert "waits on REQ-1" in cli.run("list", "--json").output
        assert "TASK-1" not in cli.run("next", exit_code=3).output
        assert "unfinished dependencies" in cli.run("run", "--ticket", "TASK-1", exit_code=1).output
        cli.run("check")
    record_request_ticket("REQ-1", "PLINTH-1", "done", None)
    assert "TASK-1" in cli.run("next").output
    assert "waits on REQ-1" not in cli.run("list", "--json").output


def test_blocked_warning_ignores_requests(cli: CliRepo):
    send_request("plinth", "app", "Request", "Description")
    record_request_ticket("REQ-1", "PLINTH-1", "done", None)
    cli.run("add", "Dependent", "-d", "Description", "-s", "blocked", "--depends-on", "REQ-1")
    assert "every depends_on ticket is done" not in cli.run("check").output


def test_request_landing_releases_dependent(runner, monkeypatch):
    from tests.test_requests import setup_runner_projects

    app = setup_runner_projects(runner)
    subprocess.run(["git", "init", "-q", "-b", "main", str(app)], check=True)
    subprocess.run(["git", "-C", str(app), "config", "user.name", "Test"], check=True)
    subprocess.run(["git", "-C", str(app), "config", "user.email", "test@example.com"], check=True)
    subprocess.run(["git", "-C", str(app), "add", "."], check=True)
    subprocess.run(["git", "-C", str(app), "commit", "-qm", "init"], check=True)
    monkeypatch.chdir(app)
    runner.run("insist", "plinth", "Request", "-d", "Description")
    runner.run("add", "Dependent", "-d", "Description", "--depends-on", "REQ-1")
    worktree = runner.tmp / "plan"
    runner.git("worktree", "add", "-qb", "plan/pull", str(worktree))
    monkeypatch.chdir(worktree)
    runner.run("inbox", "--pull")
    monkeypatch.chdir(app)
    assert "waits on REQ-1" in runner.run("list", "--json").output
    monkeypatch.chdir(worktree)
    runner.run("land")
    ticket = next((runner.root / "chitty/tasks").glob("*.md")).name.split("--")[0]
    monkeypatch.chdir(app)
    assert "waits on REQ-1" in runner.run("list", "--json").output
    runner.run("run", "--ticket", "TASK-1", exit_code=1)
    runner.git("worktree", "add", "-qb", "plan/finish", str(worktree))
    monkeypatch.chdir(worktree)
    runner.run("edit", ticket, "-s", "review")
    monkeypatch.setenv("CHITTY_ACTOR", "reviewer")
    runner.run("edit", ticket, "-s", "done", "--summary", "Finished", "--note", "Reviewed: passed")
    runner.run("land")
    monkeypatch.chdir(app)
    assert "TASK-1" in runner.run("next").output
    assert "waits on REQ-1" not in runner.run("list", "--json").output
