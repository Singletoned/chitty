import json
import multiprocessing
import subprocess
import tempfile
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import pytest
from click.testing import CliRunner
from hypothesis import HealthCheck, given, settings
from hypothesis import strategies as st

from chitty import shared_state
from chitty.cli import cli as command
from chitty.config import register_project
from chitty.inbox import suggest
from chitty.model import parse
from chitty.shared_state import record_project, send_request, waiting_requests
from chitty.store import Repo
from tests.conftest import CliRepo, make_cli, make_repo


def _send(_: int) -> str:
    return send_request("plinth", "app", "Title", "Description")


def test_concurrent_sends_get_distinct_ids(monkeypatch, tmp_path):
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path))
    with ProcessPoolExecutor(max_workers=20) as pool:
        ids = list(pool.map(_send, range(20)))
    assert set(ids) == {f"REQ-{number}" for number in range(1, 21)}


def _claim(barrier, queue):
    barrier.wait()
    queue.put(shared_state.claim_requests("plinth", ["REQ-1"]))


def test_claim_is_exclusive(monkeypatch, tmp_path):
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path))
    send_request("plinth", "app", "Title", "Description")
    context = multiprocessing.get_context("spawn")
    barrier = context.Barrier(2)
    queue = context.Queue()
    processes = [context.Process(target=_claim, args=(barrier, queue)) for _ in range(2)]
    for process in processes:
        process.start()
    results = [queue.get(timeout=10) for _ in processes]
    for process in processes:
        process.join(timeout=10)
        assert process.exitcode == 0
    assert sorted(len(result) for result in results) == [0, 1]


def test_failed_pull_releases_claim(cli: CliRepo, monkeypatch):
    setup_projects(cli)
    send_request("plinth", "app", "", "Description")
    switch_to_plinth(cli)
    states_at_creation = []
    original_add = Repo.add

    def observe_add(self, *args, **kwargs):
        states_at_creation.append(shared_state.request_status("REQ-1")["state"])
        return original_add(self, *args, **kwargs)

    monkeypatch.setattr(Repo, "add", observe_add)
    cli.run("inbox", "--pull", exit_code=1)
    assert states_at_creation == ["claimed"]
    assert [item["id"] for item in waiting_requests("plinth")] == ["REQ-1"]


def test_claimed_request_is_skipped_and_listed(cli: CliRepo, monkeypatch):
    setup_projects(cli)
    send_request("plinth", "app", "Request", "Description")
    switch_to_plinth(cli)
    subprocess.run(["git", "init", "-q", "-b", "main", str(cli.root)], check=True)
    subprocess.run(["git", "-C", str(cli.root), "add", "chitty.toml"], check=True)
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
    worktree = cli.tmp / "plan-inbox"
    subprocess.run(
        ["git", "-C", str(cli.root), "worktree", "add", "-qb", "plan/inbox", str(worktree)],
        check=True,
    )
    monkeypatch.chdir(worktree)
    shared_state.claim_requests("plinth", ["REQ-1"])
    cli.run("inbox", "--pull")
    assert not list((worktree / "chitty/tasks").glob("*.md"))
    assert "claimed REQ-1 from app  Request" in cli.run("inbox").stdout
    assert send_request("plinth", "app", "Another", "Description") == "REQ-2"
    assert shared_state.request_status("REQ-1")["state"] == "claimed"


def test_mark_failure_keeps_claim_and_names_ticket(cli: CliRepo, monkeypatch):
    setup_projects(cli)
    send_request("plinth", "app", "Request", "Description")
    switch_to_plinth(cli)

    def fail_mark(ident, ticket):
        raise OSError("disk failure")

    monkeypatch.setattr(shared_state, "mark_request_pulled", fail_mark)
    result = cli.run("inbox", "--pull", exit_code=1)
    assert "REQ-1" in result.output and "TASK-1" in result.output
    assert "disk failure" in result.output
    assert shared_state.request_status("REQ-1")["state"] == "claimed"
    assert len(list((cli.root / "chitty/tasks").glob("*.md"))) == 1


def setup_projects(cli: CliRepo) -> None:
    config = cli.root / "chitty.toml"
    config.write_text(
        config.read_text().replace(
            'default_context = "tasks"', 'default_context = "tasks"\nproject = "app"'
        )
    )
    record_project("app", "APP")
    record_project("plinth", "PLINTH")
    register_project("plinth", None)


def switch_to_plinth(cli: CliRepo) -> None:
    config = cli.root / "chitty.toml"
    config.write_text(config.read_text().replace('project = "app"', 'project = "plinth"'))


@given(
    title=st.text(alphabet="abcXYZ012 !?`:-", min_size=1, max_size=30).filter(str.strip),
    first=st.text(alphabet="abcXYZ012 !?`", min_size=1, max_size=30).filter(str.strip),
    second=st.text(alphabet="abcXYZ012 !?`", min_size=1, max_size=30).filter(str.strip),
)
@settings(suppress_health_check=[HealthCheck.function_scoped_fixture])
def test_insist_and_pull(monkeypatch: pytest.MonkeyPatch, title: str, first: str, second: str):
    title, first, second = title.strip(), first.strip(), second.strip()
    description = first + "\n" + second
    with tempfile.TemporaryDirectory() as directory, monkeypatch.context() as mp:
        cli = make_cli(make_repo(Path(directory), mp), mp)
        setup_projects(cli)
        plinth = Path(directory) / "plinth"
        plinth.mkdir()
        (plinth / "chitty.toml").write_text(
            (cli.root / "chitty.toml").read_text().replace('project = "app"', 'project = "plinth"')
        )
        for root in (cli.root, plinth):
            subprocess.run(["git", "init", "-q", "-b", "main", str(root)], check=True)
            subprocess.run(["git", "-C", str(root), "add", "chitty.toml"], check=True)
            subprocess.run(
                [
                    "git",
                    "-C",
                    str(root),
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
        result = CliRunner().invoke(
            command, ["insist", "--description-file", "-", "--", "plinth", title], input=description
        )
        assert result.exit_code == 0, result.output
        assert result.stdout.strip().splitlines() == [
            "REQ-1",
            "add it with: chitty edit <your ticket> --depends-on REQ-1",
        ]
        assert json.loads(cli.run("inbox", "plinth", "--json").stdout)[0]["title"] == title
        assert not json.loads(cli.run("inbox", "plinth", "--observations", "--json").stdout)
        for root in (cli.root, plinth):
            assert not subprocess.check_output(["git", "-C", str(root), "status", "--porcelain"])
        mp.chdir(plinth)
        assert f"request REQ-1 from app  {title}" in cli.run("inbox").stdout
        assert json.loads(cli.run("inbox", "--json").stdout) == [
            {
                "kind": "request",
                "id": "REQ-1",
                "from": "app",
                "title": title,
                "description": description,
            }
        ]
        worktree = Path(directory) / "plan-inbox"
        subprocess.run(
            ["git", "-C", str(plinth), "worktree", "add", "-qb", "plan/inbox", str(worktree)],
            check=True,
        )
        mp.chdir(worktree)
        cli.run("inbox", "--pull")
        paths = list((worktree / "chitty/tasks").glob("*.md"))
        assert len(paths) == 1
        task = parse(paths[0].read_text()).as_dict()
        assert task["title"] == title
        assert task["status"] == "to-plan"
        assert "request:REQ-1" in task["labels"]
        assert task["description"] == description
        assert "Requested by app as REQ-1." in task["notes"]
        assert not waiting_requests("plinth")
        assert (
            cli.run("insist", "app", "Back", "-d", "Description").stdout.splitlines()[0] == "REQ-2"
        )


def test_inbox_lists_requests_first(cli: CliRepo):
    setup_projects(cli)
    cli.run("insist", "plinth", "Request", "-d", "Description")
    suggest("plinth", "Suggestion", "Description", False, cli.root)
    switch_to_plinth(cli)
    assert cli.run("inbox").stdout.splitlines()[0] == "request REQ-1 from app  Request"
    assert json.loads(cli.run("inbox", "--json").stdout)[0]["kind"] == "request"
    cli.run("inbox", "--pull", "--id", "REQ-1")
    assert json.loads(cli.run("inbox", "--json").stdout)[0]["title"] == "Suggestion"


def test_requests_cannot_be_dismissed(cli: CliRepo):
    setup_projects(cli)
    cli.run("insist", "plinth", "Request", "-d", "Description")
    switch_to_plinth(cli)
    result = cli.run("inbox", "--id", "REQ-1", "--dismiss", "no", exit_code=1)
    assert (
        "requests cannot be dismissed; pull it and drop the ticket with a summary" in result.output
    )
    assert len(waiting_requests("plinth")) == 1


@given(
    state=st.sampled_from(["record", "record_inbox", "owned", "mismatch", "ownerless", "unknown"]),
    by_path=st.booleans(),
    suffix=st.text(alphabet="abcdefghijklmnopqrstuvwxyz", min_size=1, max_size=8),
)
@settings(suppress_health_check=[HealthCheck.function_scoped_fixture])
def test_insist_targets(monkeypatch: pytest.MonkeyPatch, state: str, by_path: bool, suffix: str):
    with tempfile.TemporaryDirectory() as directory, monkeypatch.context() as mp:
        cli = make_cli(make_repo(Path(directory), mp), mp)
        config = cli.root / "chitty.toml"
        config.write_text(
            config.read_text().replace(
                'default_context = "tasks"', 'default_context = "tasks"\nproject = "app"'
            )
        )
        name = "target" + suffix
        owner = Path(directory) / "owner"
        if state in ("record", "record_inbox"):
            record_project(name, "TARGET")
        if state in ("record_inbox", "ownerless"):
            register_project(name, None)
        if state in ("owned", "mismatch"):
            owner.mkdir()
            actual = name if state == "owned" else "other" + suffix
            (owner / "chitty.toml").write_text(
                config.read_text().replace('project = "app"', f'project = "{actual}"')
            )
            register_project(name, owner)
        target = str(owner) if by_path and state in ("owned", "mismatch") else name
        destination = "other" + suffix if target == str(owner) and state == "mismatch" else name
        succeeds = state in ("record", "record_inbox", "owned") or (
            state == "mismatch" and target == str(owner)
        )
        result = CliRunner().invoke(command, ["insist", target, "Title", "-d", "Description"])
        assert (result.exit_code == 0) == succeeds, result.output
        assert len(waiting_requests(destination)) == int(succeeds)
        if destination != name:
            assert not waiting_requests(name)


def test_insist_refuses_inbox_without_checkout(cli: CliRepo):
    config = cli.root / "chitty.toml"
    config.write_text(
        config.read_text().replace(
            'default_context = "tasks"', 'default_context = "tasks"\nproject = "app"'
        )
    )
    register_project("ownerless", None)
    owner = cli.tmp / "owner"
    owner.mkdir()
    (owner / "chitty.toml").write_text(
        config.read_text().replace('project = "app"', 'project = "owned"')
    )
    register_project("owned", owner)
    error = cli.run("insist", "ownerless", "Title", "-d", "Description", exit_code=1).output
    assert "cannot receive requests" in error and "chitty suggest" in error
    assert "owned" in cli.run("insist", "unknown", "Title", "-d", "Description", exit_code=1).output
    assert (
        "current project"
        in cli.run("insist", str(cli.root), "Title", "-d", "Description", exit_code=1).output
    )
    for name in ("ownerless", "owned", "app"):
        assert not waiting_requests(name)


@pytest.mark.parametrize("by_path", [False, True])
@pytest.mark.parametrize("branch", ["task-1", "old-1", "main", "plan/x", "detached"])
def test_insist_to_own_project_follows_branch(runner, by_path, branch):
    setup_projects(runner)
    config = runner.root / "chitty.toml"
    config.write_text(
        config.read_text().replace('prefix = "TASK"', 'prefix = "TASK"\nold_prefixes = ["OLD"]')
    )
    runner.git("add", "chitty.toml")
    runner.git("commit", "-qm", "configure project")
    if branch == "detached":
        runner.git("checkout", "-q", "--detach")
    elif branch != "main":
        runner.git("checkout", "-qb", branch)
    target = str(runner.root) if by_path else "app"
    succeeds = branch in ("task-1", "old-1")
    result = runner.run(
        "insist", target, "Title", "-d", "Description", exit_code=0 if succeeds else 1
    )
    if succeeds:
        assert result.stdout.splitlines()[0] == "REQ-1"
    else:
        assert "chitty add" in result.output
    assert len(waiting_requests("app")) == int(succeeds)


def test_insist_to_own_project_from_ticket_branch(runner, monkeypatch):
    setup_projects(runner)
    runner.git("add", "chitty.toml")
    runner.git("commit", "-qm", "configure project")
    ticket = runner.json("add", "Waiting", "-d", "Description", "-s", "todo")["id"]
    worktree = runner.tmp / "task"
    runner.git("worktree", "add", "-qb", "task-1", str(worktree))
    monkeypatch.chdir(worktree)
    before = runner.git("status", "--porcelain")
    result = runner.run("insist", "app", "Blocker", "-d", "Description")
    assert result.stdout.splitlines()[0] == "REQ-1"
    assert not before and not runner.git("status", "--porcelain")
    assert not subprocess.check_output(["git", "status", "--porcelain"], text=True)
    assert "request REQ-1 from app  Blocker" in runner.run("inbox").stdout
    monkeypatch.chdir(runner.root)
    runner.run("edit", ticket, "--depends-on", "REQ-1")
    assert ticket not in runner.run("next", exit_code=3).output
    plan = runner.tmp / "plan"
    runner.git("worktree", "add", "-qb", "plan/pull", str(plan))
    monkeypatch.chdir(plan)
    runner.run("inbox", "--pull")
    imported = next(
        path for path in (plan / "chitty/tasks").glob("*.md") if "Blocker" in path.read_text()
    )
    assert parse(imported.read_text()).as_dict()["status"] == "to-plan"
    runner.run("land")
    monkeypatch.chdir(runner.root)
    assert ticket not in runner.run("next", exit_code=3).output
    imported_ticket = shared_state.request_status("REQ-1")["ticket"]
    assert imported_ticket is not None
    imported_id = imported_ticket["id"]
    runner.run("edit", imported_id, "-s", "review")
    monkeypatch.setenv("CHITTY_ACTOR", "reviewer")
    runner.run(
        "edit", imported_id, "-s", "done", "--summary", "Finished", "--note", "Reviewed: passed"
    )
    assert ticket in runner.run("next").stdout


def test_insist_refusals(cli: CliRepo):
    setup_projects(cli)
    for arguments, error in [
        (
            ("unknown", "Title", "-d", "Description"),
            "unknown project 'unknown'; known projects: app, plinth",
        ),
        (("plinth", "", "-d", "Description"), "title"),
        (("plinth", "Title"), "description is required"),
    ]:
        assert error in cli.run("insist", *arguments, exit_code=1).output
    for description in ("text\n---", "\u2028"):
        add = cli.run("add", "-s", "todo", "Title", "-d", description, exit_code=1)
        insist = cli.run("insist", "plinth", "Title", "-d", description, exit_code=1)
        assert insist.output == add.output
        assert not waiting_requests("plinth")
        assert not waiting_requests("app")
    config = cli.root / "chitty.toml"
    config.write_text(config.read_text().replace('project = "app"\n', ""))
    assert (
        "no project name"
        in cli.run("insist", "plinth", "Title", "-d", "Description", exit_code=1).output
    )
    assert not waiting_requests("plinth")
    assert not waiting_requests("app")


def test_requests_unknown_id(cli: CliRepo):
    setup_projects(cli)
    assert "no request REQ-99" in cli.run("requests", "REQ-99", exit_code=1).output


def test_request_status_follows_main(runner, monkeypatch):
    cli = runner
    app = setup_runner_projects(runner)
    monkeypatch.chdir(app)
    cli.run("insist", "plinth", "Request", "-d", "Description")
    assert cli.run("requests").stdout.strip() == "REQ-1 plinth waiting Request"
    assert json.loads(cli.run("requests", "REQ-1", "--json").stdout) == [
        {
            "id": "REQ-1",
            "from": "app",
            "to": "plinth",
            "title": "Request",
            "state": "waiting",
            "ticket": None,
        }
    ]
    worktree = runner.tmp / "plan"
    runner.git("worktree", "add", "-qb", "plan/pull", str(worktree))
    monkeypatch.chdir(worktree)
    cli.run("inbox", "--pull")
    monkeypatch.chdir(app)
    assert cli.run("requests").stdout.strip() == "REQ-1 plinth pulled Request"
    monkeypatch.chdir(worktree)
    cli.run("land")
    ticket = next((runner.root / "chitty/tasks").glob("*.md"))
    ident = ticket.name.split("--")[0]
    monkeypatch.chdir(app)
    assert cli.run("requests").stdout.strip() == f"REQ-1 plinth {ident} to-plan Request"
    runner.git("worktree", "add", "-qb", "plan/edit", str(worktree))
    monkeypatch.chdir(worktree)
    cli.run("edit", ident, "-s", "todo")
    monkeypatch.chdir(app)
    assert cli.run("requests").stdout.strip() == f"REQ-1 plinth {ident} to-plan Request"
    monkeypatch.chdir(worktree)
    cli.run("land")
    monkeypatch.chdir(app)
    assert cli.run("requests").stdout.strip() == f"REQ-1 plinth {ident} todo Request"
    runner.git("worktree", "add", "-qb", "plan/drop", str(worktree))
    monkeypatch.chdir(worktree)
    cli.run("edit", ident, "-s", "dropped", "--summary", "Not ours")
    cli.run("land")
    monkeypatch.chdir(app)
    assert cli.run("requests").stdout == (
        f"REQ-1 plinth {ident} dropped Request\n  summary: Not ours\n"
    )
    assert json.loads(cli.run("requests", "REQ-1", "--json").stdout) == [
        {
            "id": "REQ-1",
            "from": "app",
            "to": "plinth",
            "title": "Request",
            "state": "tracked",
            "ticket": {"id": ident, "status": "dropped", "summary": "Not ours"},
        }
    ]


def setup_runner_projects(runner):
    config = runner.root / "chitty.toml"
    config.write_text(
        config.read_text().replace(
            'default_context = "tasks"', 'default_context = "tasks"\nproject = "plinth"'
        )
    )
    runner.git("add", "chitty.toml")
    runner.git("commit", "-qm", "set project")
    record_project("app", "APP")
    record_project("plinth", "PLINTH")
    register_project("plinth", None)
    app = runner.tmp / "app"
    app.mkdir()
    (app / "chitty.toml").write_text(
        config.read_text().replace('project = "plinth"', 'project = "app"')
    )
    return app


def tracked_status(ident: str) -> str:
    from chitty.shared_state import request_status

    ticket = request_status(ident)["ticket"]
    assert ticket is not None
    return ticket["status"]


def test_landing_records_every_requested_ticket(runner, monkeypatch):
    from chitty.shared_state import request_status

    config = runner.root / "chitty.toml"
    config.write_text(
        config.read_text().replace(
            'default_context = "tasks"', 'default_context = "tasks"\nproject = "plinth"'
        )
    )
    runner.git("add", "chitty.toml")
    runner.git("commit", "-qm", "set project")
    send_request("plinth", "app", "One", "Description")
    send_request("plinth", "app", "Two", "Description")
    worktree = runner.tmp / "plan"
    runner.git("worktree", "add", "-qb", "plan/test", str(worktree))
    monkeypatch.chdir(worktree)
    runner.run("inbox", "--pull")
    provisional = {
        label: path.name.split("--")[0]
        for path in (worktree / "chitty/tasks").glob("*.md")
        for label in parse(path.read_text()).as_dict()["labels"]
    }
    assert request_status("REQ-1")["state"] == "pulled"
    runner.run("land")
    first = request_status("REQ-1")["ticket"]
    second = request_status("REQ-2")["ticket"]
    assert first is not None and second is not None
    landed = list((runner.root / "chitty/tasks").glob("*.md"))
    by_request = {
        label: path.name.split("--")[0]
        for path in landed
        for label in parse(path.read_text()).as_dict()["labels"]
    }
    assert first["id"] == by_request["request:REQ-1"]
    assert second["id"] == by_request["request:REQ-2"]
    assert provisional["request:REQ-1"] != first["id"]
    assert provisional["request:REQ-2"] != second["id"]
    assert first["id"] != second["id"]
    assert first["status"] == second["status"] == "to-plan"
    monkeypatch.chdir(runner.root)
    runner.git("worktree", "add", "-qb", "plan/edit", str(worktree))
    monkeypatch.chdir(worktree)
    runner.run("edit", first["id"], "-s", "todo")
    assert tracked_status("REQ-1") == "to-plan"
    runner.run("land")
    assert tracked_status("REQ-1") == "todo"
    monkeypatch.chdir(runner.root)
    runner.git("worktree", "add", "-qb", "plan/drop", str(worktree))
    monkeypatch.chdir(worktree)
    runner.run("edit", first["id"], "-s", "dropped", "--summary", "Not ours")
    runner.run("land")
    assert request_status("REQ-1")["ticket"] == {
        "id": first["id"],
        "status": "dropped",
        "summary": "Not ours",
    }
    monkeypatch.chdir(runner.root)
    assert runner.run("requests", "REQ-1").stdout == (
        f"REQ-1 plinth {first['id']} dropped One\n  summary: Not ours\n"
    )
    assert json.loads(runner.run("requests", "REQ-1", "--json").stdout) == [
        {
            "id": "REQ-1",
            "from": "app",
            "to": "plinth",
            "title": "One",
            "state": "tracked",
            "ticket": {"id": first["id"], "status": "dropped", "summary": "Not ours"},
        }
    ]


def test_main_commit_records_status(runner):

    send_request("plinth", "app", "Request", "Description")
    ticket = runner.json(
        "add", "Request", "-d", "Description", "-s", "to-plan", "--label", "request:REQ-1"
    )["id"]
    assert tracked_status("REQ-1") == "to-plan"
    runner.run("edit", ticket, "-s", "todo")
    assert tracked_status("REQ-1") == "todo"
    config = runner.root / "chitty.toml"
    config.write_text(config.read_text().replace("autocommit = true", "autocommit = false"))
    runner.run("edit", ticket, "-s", "dropped", "--summary", "Not ours")
    assert tracked_status("REQ-1") == "todo"


def test_runner_landing_records_status(runner, monkeypatch):
    app = setup_runner_projects(runner)
    monkeypatch.chdir(app)
    runner.run("insist", "plinth", "Request", "-d", "Description")
    worktree = runner.tmp / "plan"
    runner.git("worktree", "add", "-qb", "plan/pull", str(worktree))
    monkeypatch.chdir(worktree)
    runner.run("inbox", "--pull")
    runner.run("land")
    monkeypatch.chdir(runner.root)
    ident = next((runner.root / "chitty/tasks").glob("*.md")).name.split("--")[0]
    runner.run("edit", ident, "-s", "todo")
    runner.write_fake(
        'text = text.replace("status: doing", "status: review")\n'
        'if sys.argv[1] == "review":\n'
        '    text = text.replace("status: review", "status: done")'
    )
    runner.run("run", "--ticket", ident)
    runner.run("run", "--mode", "review")
    monkeypatch.chdir(app)
    assert runner.run("requests").stdout.strip() == f"REQ-1 plinth {ident} done Request"


def test_request_lock_is_reentrant(monkeypatch, tmp_path):
    import sys

    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path))
    subprocess.run(
        [
            sys.executable,
            "-c",
            (
                "from chitty.shared_state import request_lock; "
                "exec('with request_lock():\\n with request_lock(): pass')"
            ),
        ],
        check=True,
        timeout=5,
    )
