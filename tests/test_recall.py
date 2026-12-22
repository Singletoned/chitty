import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime
from pathlib import Path
from threading import Barrier

import pytest
from hypothesis import HealthCheck, assume, example, given, settings
from hypothesis import strategies as st

from chitty import locks, mcp, planning, recall
from chitty import run as runner
from chitty.errors import ChittyError
from chitty.ids import TaskId
from chitty.markdown import escape_literal_asterisks
from chitty.model import STATUSES, parse
from chitty.run import _return_to_planning, apply_recalls
from chitty.store import Repo
from tests import examples
from tests.conftest import CliRepo, RunnerRepo
from tests.support import git


@pytest.mark.parametrize(
    "case", ["success", "failure", "continuation", "stop-reason", "blocked", "review", "rebase"]
)
def test_runner_applies_recall_on_exit(runner: RunnerRepo, case: str) -> None:
    ticket = runner.ticket()
    mark = runner.root / ".git" / "chitty" / "recalls" / ticket
    if case in {"review", "rebase"}:
        shared = runner.root / "feature.txt"
        shared.write_text("base\n")
        runner.git("add", "feature.txt")
        runner.git("commit", "-qm", "base")
        runner.git("switch", "-qc", ticket.lower())
        path = next((runner.root / "chitty" / "tasks").glob(f"{ticket}--*.md"))
        path.write_text(parse(path.read_text()).with_field("status", "review").render())
        shared.write_text("branch\n")
        runner.git("add", "feature.txt", str(path))
        runner.git("commit", "-qm", "work")
        runner.git("switch", "-q", "main")
        if case == "rebase":
            shared.write_text("main\n")
            runner.git("add", "feature.txt")
            runner.git("commit", "-qm", "conflicting work")
    mark_code = (
        f"Path({str(mark.parent)!r}).mkdir(parents=True, exist_ok=True)\n"
        f"Path({str(mark)!r}).write_text('### 2026-01-01T00:00:00Z recaller\\n\\nReason\\n')\n"
    )
    if case == "continuation":
        mark_code = "if continued:\n" + "".join(f"    {line}\n" for line in mark_code.splitlines())
    if case == "stop-reason":
        mark_code = (
            f"if len(Path({str(runner.invocations)!r}).read_text().splitlines()) == 3:\n"
            + "".join(f"    {line}\n" for line in mark_code.splitlines())
        )
    if case == "review":
        mark_code = (
            "text = text.replace('status: review', 'status: done')\n"
            "path.write_text(text)\n"
            "subprocess.run(['git', 'add', str(path)], check=True)\n"
            "subprocess.run(['git', 'commit', '-qm', 'done'], check=True)\n" + mark_code
        )
    if case == "blocked":
        mark_code = (
            "text = text.replace('status: doing', 'status: blocked')\n"
            "path.write_text(text)\n"
            "subprocess.run(['git', 'add', str(path)], check=True)\n"
            "subprocess.run(['git', 'commit', '-qm', 'blocked'], check=True)\n" + mark_code
        )
    runner.write_fake(mark_code + ("sys.exit(1)\n" if case == "failure" else ""))
    result = runner.run("run", "--ticket", ticket)
    assert "recalled" in result.output
    data = runner.json("show", ticket)
    assert data["status"] == "planning"
    assert data["owner"] == "recaller"
    assert "Reason" in data["notes"]
    assert not mark.exists()
    seen = runner.invocations_seen()
    assert len(seen) == {"continuation": 2, "stop-reason": 3}.get(case, 1)
    if case in {"review", "rebase"}:
        assert seen[0][0] == case
        assert (runner.root / "feature.txt").read_text() == (
            "main\n" if case == "rebase" else "base\n"
        )
    assert not (runner.root.parent / ".worktrees" / ticket.lower()).exists()
    assert not runner.git("branch", "--list", ticket.lower()).strip()


@pytest.mark.parametrize("obstacle", ["lock", "dirty"])
def test_runner_recall_not_applied(runner: RunnerRepo, obstacle: str) -> None:
    ticket = runner.ticket()
    mark = runner.root / ".git" / "chitty" / "recalls" / ticket
    report = runner.tmp / "report"
    reporter = runner.bindir / "report"
    reporter.write_text(
        f"#!{sys.executable}\nimport sys\nopen({str(report)!r}, 'w').write(sys.argv[1])\n"
    )
    reporter.chmod(0o755)
    config = runner.root / "chitty.toml"
    config.write_text(
        config.read_text().replace(
            'setup = "true"', 'setup = "true"\nerror_reporter = "report {message}"'
        )
    )
    runner.git("add", "chitty.toml")
    runner.git("commit", "-qm", "configure reporter")
    runner.write_fake(
        f"Path({str(mark.parent)!r}).mkdir(parents=True, exist_ok=True)\n"
        f"Path({str(mark)!r}).write_text('### 2026-01-01T00:00:00Z recaller\\n\\nReason\\n')\n"
        + ("Path('uncommitted.txt').write_text('work')\n" if obstacle == "dirty" else "")
    )
    lock = runner.root / ".git" / "chitty" / "plan" / f"{ticket}.lock"
    lock.parent.mkdir(parents=True, exist_ok=True)
    script = (
        "import fcntl, sys; f = open(sys.argv[1], 'a'); "
        "fcntl.flock(f, fcntl.LOCK_EX); print('ready', flush=True); sys.stdin.read()"
    )
    holder = None
    try:
        if obstacle == "lock":
            holder = subprocess.Popen(
                [sys.executable, "-c", script, str(lock)],
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                text=True,
            )
            assert holder.stdout is not None and holder.stdout.readline().strip() == "ready"
        result = runner.run("run", "--ticket", ticket, exit_code=1 if obstacle == "dirty" else 0)
        if obstacle == "lock":
            assert "left for the next run" in result.output
            assert not report.exists()
        else:
            assert "uncommitted.txt" in report.read_text()
        assert mark.exists()
        assert len(runner.invocations_seen()) == 1
        assert runner.json("show", ticket)["status"] == "doing"
    finally:
        if holder is not None:
            assert holder.stdin is not None
            holder.stdin.close()
            holder.wait(timeout=10)


@pytest.mark.parametrize("mode", [(), ("--mode", "plan")])
def test_run_applies_recalls_first(runner: RunnerRepo, mode: tuple[str, ...]) -> None:
    config = runner.root / "chitty.toml"
    config.write_text(
        config.read_text().replace(
            'setup = "true"', 'setup = "true"\ncold_read_command = "true {prompt}"'
        )
        + '\n[plan_commands]\nstart = "true {session} {prompt}"\n'
        + 'resume = "true {session} {prompt}"\n'
    )
    runner.git("add", "chitty.toml")
    runner.git("commit", "-qm", "configure planning")
    tickets = [runner.ticket() for _ in range(3)]
    for ticket, status in zip(tickets[:2], ("doing", "done"), strict=True):
        tree = runner.tmp / ticket.lower()
        git(runner.root, "worktree", "add", "-b", ticket.lower(), str(tree))
        path = next((tree / "chitty/tasks").glob(f"{ticket}--*.md"))
        path.write_text(parse(path.read_text()).with_field("status", status).render())
        git(tree, "add", "--all")
        git(tree, "commit", "-qm", "work")
    path = next((runner.root / "chitty/tasks").glob(f"{tickets[2]}--*.md"))
    path.write_text(parse(path.read_text()).with_field("status", "planning").render())
    runner.git("add", str(path))
    runner.git("commit", "-qm", "planning")
    tree = runner.tmp / "plan-tree"
    git(runner.root, "worktree", "add", "-b", "plan/loop-task-3", str(tree))
    directory = planning.plan_directory(runner.root)
    directory.mkdir(parents=True, exist_ok=True)
    (directory / f"{tickets[2]}.yaml").write_text(f"cwd: {tree}\n")
    for ticket in tickets:
        recall.write_mark(runner.root, ticket, "Reconsider", "person", datetime.now(UTC))
    runner.run("run", *mode, exit_code=3)
    assert not runner.invocations_seen()
    for ticket in tickets:
        assert recall.read_mark(runner.root, ticket) is None
        assert runner.json("show", ticket)["status"] == "planning"
    assert not runner.git("branch", "--list", tickets[1].lower()).strip()


@pytest.mark.parametrize("mode", [(), ("--mode", "plan")])
def test_run_recall_failure_reported(runner: RunnerRepo, mode: tuple[str, ...]) -> None:
    ticket = runner.ticket()
    tree = runner.tmp / "worker"
    git(runner.root, "worktree", "add", "-b", ticket.lower(), str(tree))
    path = next((tree / "chitty/tasks").glob(f"{ticket}--*.md"))
    path.write_text(parse(path.read_text()).with_field("status", "doing").render())
    git(tree, "add", "--all")
    git(tree, "commit", "-qm", "work")
    (tree / "uncommitted.txt").write_text("work")
    report = runner.tmp / "report"
    reporter = runner.bindir / "report"
    reporter.write_text(
        f"#!{sys.executable}\nimport sys\nopen({str(report)!r}, 'a').write(sys.argv[1] + '\\n')\n"
    )
    reporter.chmod(0o755)
    config = runner.root / "chitty.toml"
    config.write_text(
        config.read_text().replace(
            'setup = "true"',
            'setup = "true"\nerror_reporter = "report {message}"\n'
            'cold_read_command = "true {prompt}"',
        )
        + '\n[plan_commands]\nstart = "true {session} {prompt}"\n'
        + 'resume = "true {session} {prompt}"\n'
    )
    runner.git("add", "chitty.toml")
    runner.git("commit", "-qm", "reporter")
    recall.write_mark(runner.root, ticket, "Reconsider", "person", datetime.now(UTC))
    result = runner.run("run", *mode, exit_code=1)
    assert str(tree) in result.output and "uncommitted.txt" in result.output
    assert not runner.invocations_seen()
    assert recall.read_mark(runner.root, ticket) is not None
    if mode:
        assert not report.exists()
    else:
        assert report.read_text().count("uncommitted.txt") == 1


def setup_ticket(cli: CliRepo) -> None:
    config = cli.root / "chitty.toml"
    config.write_text(config.read_text().replace("autocommit = false", "autocommit = true"))
    git(cli.root, "init", "--quiet", "-b", "main")
    git(cli.root, "config", "user.email", "test@example.com")
    git(cli.root, "config", "user.name", "Test")
    git(cli.root, "add", "--all")
    git(cli.root, "commit", "--quiet", "-m", "setup")
    cli.run("add", "-s", "todo", "Example", "-d", "Example description")


@settings(max_examples=examples(25), suppress_health_check=[HealthCheck.function_scoped_fixture])
@given(
    status=st.sampled_from([status for status in STATUSES if status not in {"done", "dropped"}]),
    reason=st.text(max_size=100),
)
@example(status="planning", reason="**Bold** and `code`\n\n- café 🐙")
@example(status="backlog", reason="0*")
def test_recall_unheld_ticket(
    cli: CliRepo, monkeypatch: pytest.MonkeyPatch, status: str, reason: str
) -> None:
    base = cli.root / ".git" / "recall-test-base"
    if not base.exists():
        setup_ticket(cli)
        base.write_text(git(cli.root, "rev-parse", "HEAD").strip())
    git(cli.root, "reset", "--hard", base.read_text())
    path = next((cli.root / "chitty/tasks").glob("TASK-1--*.md"))
    task = parse(path.read_text()).with_field("status", status)
    try:
        expected_notes = task.with_stamped_note(
            [escape_literal_asterisks(reason)], datetime.now(UTC), "test-agent"
        ).section("Notes")
    except ChittyError:
        assume(False)
    task = task.with_history(datetime.now(UTC), "previous-planner", "to-plan", "planning")
    path.write_text(task.render())
    git(cli.root, "add", "--all")
    git(cli.root, "commit", "--quiet", "-m", "prepare", "--allow-empty")
    cli.run("edit", "TASK-1", "--recall", "--note", reason)
    data = cli.json("show", "TASK-1")
    assert data["status"] == "planning"
    assert data["owner"] == "test-agent"
    assert expected_notes is not None
    assert data["notes"].split("\n", 1)[1] == expected_notes.split("\n", 1)[1]
    assert recall.read_mark(cli.root, "TASK-1") is None
    cli.run("edit", "TASK-1", "--note", "Allowed")
    monkeypatch.setenv("CHITTY_ACTOR", "previous-planner")
    assert "test-agent" in cli.run("edit", "TASK-1", "--note", "Denied", exit_code=1).output
    monkeypatch.setenv("CHITTY_ACTOR", "test-agent")


@pytest.mark.parametrize("status", ["doing", "review", "blocked", "done"])
@pytest.mark.parametrize("kind", ["code", "ticket", "no-worktree"])
def test_apply_recall_branch(cli: CliRepo, status: str, kind: str) -> None:
    setup_ticket(cli)
    worktree = cli.tmp / "worker"
    git(cli.root, "worktree", "add", "-b", "task-1", str(worktree))
    path = next((worktree / "chitty/tasks").glob("TASK-1--*.md"))
    path.write_text(parse(path.read_text()).with_field("status", status).render())
    if kind == "code":
        (worktree / "feature.txt").write_text("feature")
    git(worktree, "add", "--all")
    git(worktree, "commit", "--quiet", "-m", "work", "--allow-empty")
    if kind == "no-worktree":
        git(cli.root, "worktree", "remove", str(worktree))
    cli.run("edit", "TASK-1", "--recall", "--note", "Reconsider")
    repo = Repo.open(cli.root)
    common = cli.root / ".git" / "chitty"
    for lock in (common / "run" / "TASK-1.lock", common / "plan" / "TASK-1.lock"):
        lock.parent.mkdir(parents=True, exist_ok=True)
        script = (
            "import fcntl, sys; "
            "f = open(sys.argv[1], 'a'); fcntl.flock(f, fcntl.LOCK_EX); "
            "print('ready', flush=True); sys.stdin.read()"
        )
        with subprocess.Popen(
            [sys.executable, "-c", script, str(lock)],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            text=True,
        ) as holder:
            assert holder.stdout is not None and holder.stdout.readline().strip() == "ready"
            try:
                apply_recalls(repo)
                assert recall.read_mark(cli.root, "TASK-1") is not None
            finally:
                assert holder.stdin is not None
                holder.stdin.close()
    apply_recalls(repo)
    data = cli.json("show", "TASK-1")
    assert data["status"] == "planning" and data["owner"] == "test-agent"
    assert data["notes"].count("Reconsider") == 1
    assert not (cli.root / "feature.txt").exists()
    assert not git(cli.root, "branch", "--list", "task-1").strip()
    assert not worktree.exists()
    assert recall.read_mark(cli.root, "TASK-1") is None


def test_apply_recall_plan_worktree(cli: CliRepo, monkeypatch: pytest.MonkeyPatch) -> None:
    setup_ticket(cli)
    tree = cli.tmp / "plan-loop-task-1"
    git(cli.root, "worktree", "add", "-b", "plan/loop-task-1", str(tree))
    directory = planning.plan_directory(cli.root)
    directory.mkdir(parents=True)
    (directory / "TASK-1.yaml").write_text(f"cwd: {tree}\n")
    (directory / "TASK-1.session").write_text(f"cwd: {tree}\n")
    (directory / "TASK-2.yaml").write_text("other")
    with planning.hold_session_lock(directory, "TASK-1"):
        cli.run("edit", "TASK-1", "--recall", "--note", "Reconsider plan")
    monkeypatch.setenv("CHITTY_ACTOR", "applying-agent")
    apply_recalls(Repo.open(cli.root))
    data = cli.json("show", "TASK-1")
    assert data["status"] == "planning" and data["owner"] == "test-agent"
    assert "test-agent" in cli.run("edit", "TASK-1", "--note", "Denied", exit_code=1).output
    assert "Reconsider plan" in data["notes"] and str(tree) in data["notes"]
    assert tree.is_dir() and (directory / "TASK-2.yaml").exists()
    assert not (directory / "TASK-1.yaml").exists()
    assert not (directory / "TASK-1.session").exists()
    assert recall.read_mark(cli.root, "TASK-1") is None


@pytest.mark.parametrize("kind", ["code", "ticket"])
@pytest.mark.parametrize("point", ["edit", "code-note", "copy", "worktree", "branch", "mark"])
def test_apply_recall_recovery(
    cli: CliRepo, monkeypatch: pytest.MonkeyPatch, kind: str, point: str
) -> None:
    setup_ticket(cli)
    tree = cli.tmp / "worker"
    git(cli.root, "worktree", "add", "-b", "task-1", str(tree))
    ticket = next((tree / "chitty/tasks").glob("TASK-1--*.md"))
    ticket.write_text(parse(ticket.read_text()).with_field("status", "doing").render())
    git(tree, "add", str(ticket))
    git(tree, "commit", "--quiet", "-m", "start")
    if kind == "code":
        (tree / "feature.txt").write_text("feature")
        git(tree, "add", "feature.txt")
        git(tree, "commit", "--quiet", "-m", "feature")
    cli.run("edit", "TASK-1", "--recall", "--note", "Return")
    repo = Repo.open(cli.root)

    with monkeypatch.context() as patch:
        if point == "edit" or (point == "code-note" and kind == "ticket"):
            original = runner._apply_recall_edit

            def stop_edit(*args, **kwargs):
                original(*args, **kwargs)
                raise RuntimeError("interrupted")

            patch.setattr(runner, "_apply_recall_edit", stop_edit)
        elif point == "code-note":
            original_commit = runner._commit_recall_task

            def stop_note(repo, stored, task):
                original_commit(repo, stored, task)
                if "Branch removed on return" in (task.section("Notes") or ""):
                    raise RuntimeError("interrupted")

            patch.setattr(runner, "_commit_recall_task", stop_note)
        elif point == "copy":

            def stop_copy(root, path):
                raise RuntimeError("interrupted")

            patch.setattr(runner.git, "remove_worktree", stop_copy)
        elif point == "worktree":
            original_remove = runner.git.remove_worktree

            def stop_worktree(root, path):
                original_remove(root, path)
                raise RuntimeError("interrupted")

            patch.setattr(runner.git, "remove_worktree", stop_worktree)
        elif point == "branch":
            original_delete = runner.git.force_delete_branch

            def stop_branch(root, branch):
                original_delete(root, branch)
                raise RuntimeError("interrupted")

            patch.setattr(runner.git, "force_delete_branch", stop_branch)
        else:
            original_unlink = Path.unlink

            def stop_mark(path, *args, **kwargs):
                if path == recall.mark_path(cli.root, "TASK-1"):
                    raise RuntimeError("interrupted")
                return original_unlink(path, *args, **kwargs)

            patch.setattr(Path, "unlink", stop_mark)
        with pytest.raises(RuntimeError, match="interrupted"):
            apply_recalls(repo)
    apply_recalls(repo)
    data = cli.json("show", "TASK-1")
    assert data["status"] == "planning" and data["owner"] == "test-agent"
    assert data["notes"].count("Return") == 1
    assert data["notes"].count("Branch removed on return") == (kind == "code")
    assert not (cli.root / "feature.txt").exists()
    assert not git(cli.root, "branch", "--list", "task-1").strip()
    assert recall.read_mark(cli.root, "TASK-1") is None


@pytest.mark.parametrize("obstacle", ["dirty", "rebase"])
def test_apply_recall_failures(cli: CliRepo, obstacle: str) -> None:
    setup_ticket(cli)
    cli.run("add", "-s", "todo", "Landed", "-d", "description")
    cli.run("add", "-s", "todo", "Clean", "-d", "description")
    (cli.root / "conflict.txt").write_text("base\n")
    git(cli.root, "add", "conflict.txt")
    git(cli.root, "commit", "--quiet", "-m", "base")
    tree = cli.tmp / "worker"
    git(cli.root, "worktree", "add", "-b", "task-1", str(tree))
    if obstacle == "dirty":
        (tree / "dirty.txt").write_text("unfinished")
    else:
        (tree / "conflict.txt").write_text("branch\n")
        git(tree, "add", "conflict.txt")
        git(tree, "commit", "--quiet", "-m", "branch")
        (cli.root / "conflict.txt").write_text("main\n")
        git(cli.root, "add", "conflict.txt")
        git(cli.root, "commit", "--quiet", "-m", "main")
        result = subprocess.run(
            ["git", "rebase", "main"], cwd=tree, capture_output=True, check=False
        )
        assert result.returncode != 0 and runner.git.rebase_in_progress(tree)
    landed = next((cli.root / "chitty/tasks").glob("TASK-2--*.md"))
    landed.write_text(parse(landed.read_text()).with_field("status", "done").render())
    git(cli.root, "add", str(landed))
    git(cli.root, "commit", "--quiet", "-m", "landed")
    before = landed.read_text()
    for task_id in ("TASK-1", "TASK-2", "TASK-3"):
        recall.write_mark(cli.root, task_id, "Reason", "recaller", datetime.now(UTC))
    with pytest.raises(ChittyError) as error:
        apply_recalls(Repo.open(cli.root))
    message = str(error.value)
    assert all(
        value in message
        for value in ("TASK-1", "TASK-2", "recaller", "Reason", "revert", "replacement")
    )
    assert ("dirty.txt" if obstacle == "dirty" else "rebase") in message
    assert landed.read_text() == before
    assert recall.read_mark(cli.root, "TASK-1") is not None
    assert recall.read_mark(cli.root, "TASK-2") is None
    assert recall.read_mark(cli.root, "TASK-3") is None
    assert cli.json("show", "TASK-3")["status"] == "planning"


@settings(max_examples=examples(25), suppress_health_check=[HealthCheck.function_scoped_fixture])
@given(reason=st.text(max_size=100))
@example(reason="**Bold** and `code`\n\n- café 🐙")
def test_apply_recall_note_text(cli: CliRepo, reason: str) -> None:
    base = cli.root / ".git" / "recall-property-base"
    if not base.exists():
        setup_ticket(cli)
        base.write_text(git(cli.root, "rev-parse", "HEAD").strip())
    git(cli.root, "reset", "--hard", base.read_text())
    task = parse(next((cli.root / "chitty/tasks").glob("TASK-1--*.md")).read_text())
    try:
        task.with_stamped_note([escape_literal_asterisks(reason)], datetime.now(UTC), "test-agent")
    except ChittyError:
        assume(False)
    assume(bool(reason.strip()))
    cli.run("edit", "TASK-1", "--recall", "--note", reason)
    expected = cli.json("show", "TASK-1")["notes"].split("\n", 1)[1]
    git(cli.root, "reset", "--hard", base.read_text())
    with locks.run_lock(cli.root, "TASK-1", actor="worker", mode="work"):
        cli.run("edit", "TASK-1", "--recall", "--note", reason)
    apply_recalls(Repo.open(cli.root))
    actual = cli.json("show", "TASK-1")
    assert actual["notes"].split("\n", 1)[1] == expected
    assert actual["owner"] == "test-agent"


def test_apply_recall_plan_worktree_without_record(cli: CliRepo) -> None:
    setup_ticket(cli)
    tree = cli.tmp / "plan-loop-task-1"
    git(cli.root, "worktree", "add", "-b", "plan/loop-task-1", str(tree))
    recall.write_mark(cli.root, "TASK-1", "Reason", "person", datetime.now(UTC))
    apply_recalls(Repo.open(cli.root))
    assert str(tree) in cli.json("show", "TASK-1")["notes"]
    assert tree.is_dir()


@pytest.mark.parametrize("record", ["[]", "cwd: 42", "cwd: /does/not/exist", "["])
def test_apply_recall_invalid_plan_record(cli: CliRepo, record: str) -> None:
    setup_ticket(cli)
    directory = planning.plan_directory(cli.root)
    directory.mkdir(parents=True)
    (directory / "TASK-1.yaml").write_text(record)
    recall.write_mark(cli.root, "TASK-1", "Reason", "person", datetime.now(UTC))
    if record == "cwd: /does/not/exist":
        apply_recalls(Repo.open(cli.root))
        assert recall.read_mark(cli.root, "TASK-1") is None
    else:
        with pytest.raises(ChittyError, match="invalid planning record"):
            apply_recalls(Repo.open(cli.root))
        assert recall.read_mark(cli.root, "TASK-1") is not None


def test_apply_recall_missing_ticket(cli: CliRepo) -> None:
    setup_ticket(cli)
    recall.write_mark(cli.root, "TASK-99", "Reason", "person", datetime.now(UTC))
    with pytest.raises(ChittyError, match="TASK-99.*no copy on main"):
        apply_recalls(Repo.open(cli.root), TaskId.parse("TASK-99"))
    assert recall.read_mark(cli.root, "TASK-99") is not None


def test_apply_recall_existing_note_reference(cli: CliRepo) -> None:
    setup_ticket(cli)
    when = datetime(2026, 1, 1, tzinfo=UTC)
    path = next((cli.root / "chitty/tasks").glob("TASK-1--*.md"))
    task = parse(path.read_text()).with_stamped_note(["Earlier"], when, "person")
    path.write_text(task.render())
    git(cli.root, "add", str(path))
    git(cli.root, "commit", "--quiet", "-m", "earlier note")
    recall.write_mark(cli.root, "TASK-1", "Recall reason", "person", when)
    apply_recalls(Repo.open(cli.root))
    data = cli.json("show", "TASK-1")
    assert data["status"] == "planning" and data["owner"] == "person"
    assert "Earlier" in data["notes"] and "Recall reason" in data["notes"]


def test_apply_recall_repeated_identical_mark(cli: CliRepo) -> None:
    setup_ticket(cli)
    when = datetime(2026, 1, 1, tzinfo=UTC)
    for _ in range(2):
        recall.write_mark(cli.root, "TASK-1", "Reason", "person", when)
        apply_recalls(Repo.open(cli.root))
    assert cli.json("show", "TASK-1")["notes"].count("Reason") == 2


def test_apply_recall_without_autocommit(cli: CliRepo) -> None:
    setup_ticket(cli)
    config = cli.root / "chitty.toml"
    config.write_text(config.read_text().replace("autocommit = true", "autocommit = false"))
    git(cli.root, "add", str(config))
    git(cli.root, "commit", "--quiet", "-m", "disable autocommit")
    recall.write_mark(cli.root, "TASK-1", "Reason", "person", datetime.now(UTC))
    apply_recalls(Repo.open(cli.root), TaskId.parse("TASK-1"))
    assert cli.json("show", "TASK-1")["owner"] == "person"
    assert not git(cli.root, "status", "--porcelain").strip()


def test_recall_held_ticket(cli: CliRepo) -> None:
    setup_ticket(cli)
    with locks.run_lock(cli.root, "TASK-1", actor="worker", mode="work"):
        cli.run("edit", "TASK-1", "--recall", "--note", "Reconsider")
        assert "recalled by test-agent" in cli.run("show", "TASK-1").output
        assert "recalled by test-agent" in cli.run("list").output
        assert (
            "test-agent"
            in cli.run("edit", "TASK-1", "--recall", "--note", "Again", exit_code=1).output
        )
    assert "Reconsider" in (recall.read_mark(cli.root, "TASK-1") or "")


@pytest.mark.parametrize("branch_status", ["doing", "done"])
def test_recall_newer_branch(cli: CliRepo, branch_status: str) -> None:
    setup_ticket(cli)
    worktree = cli.tmp / "worker"
    git(cli.root, "worktree", "add", "-b", "task-1", str(worktree))
    path = next((worktree / "chitty/tasks").glob("TASK-1--*.md"))
    path.write_text(parse(path.read_text()).with_field("status", branch_status).render())
    git(worktree, "add", "--all")
    git(worktree, "commit", "--quiet", "-m", "branch progress")
    cli.run("edit", "TASK-1", "--recall", "--note", "Return branch")
    assert "Return branch" in (recall.read_mark(cli.root, "TASK-1") or "")
    main_path = next((cli.root / "chitty/tasks").glob("TASK-1--*.md"))
    assert parse(main_path.read_text()).frontmatter.status == "todo"


def test_return_to_planning_recovers_after_ticket_copy(
    cli: CliRepo, monkeypatch: pytest.MonkeyPatch
) -> None:
    setup_ticket(cli)
    worktree = cli.tmp / "worker"
    git(cli.root, "worktree", "add", "-b", "task-1", str(worktree))
    (worktree / "feature.txt").write_text("work\n")
    git(worktree, "add", "feature.txt")
    git(worktree, "commit", "--quiet", "-m", "feature")
    repo = Repo.open(cli.root)
    from chitty import git as chitty_git

    remove = chitty_git.remove_worktree
    with monkeypatch.context() as patch:

        def interrupted(root: Path, path: Path) -> None:
            raise RuntimeError("interrupted after copying ticket")

        patch.setattr(chitty_git, "remove_worktree", interrupted)
        with pytest.raises(RuntimeError, match="interrupted"):
            _return_to_planning(repo, worktree, TaskId.parse("TASK-1"))
    _return_to_planning(repo, worktree, TaskId.parse("TASK-1"))
    assert not worktree.exists()
    text = next((cli.root / "chitty/tasks").glob("TASK-1--*.md")).read_text()
    assert text.count("Branch removed on return to planning") == 1
    assert not (cli.root / "feature.txt").exists()
    assert remove is chitty_git.remove_worktree


def test_planning_session_recall(cli: CliRepo) -> None:
    setup_ticket(cli)
    with planning.hold_session_lock(planning.plan_directory(cli.root), "TASK-1"):
        cli.run("edit", "TASK-1", "--recall", "--note", "Planning in progress")
    assert "Planning in progress" in (recall.read_mark(cli.root, "TASK-1") or "")
    assert cli.json("show", "TASK-1")["status"] == "todo"


@pytest.mark.parametrize(
    ("before", "after", "via_mcp"),
    [
        ("doing", "review", False),
        ("review", "done", True),
        ("planning", "to-approve", False),
        ("planning", "todo", False),
    ],
)
def test_recalled_ticket_cannot_move_on(
    cli: CliRepo, before: str, after: mcp.Status, via_mcp: bool
) -> None:
    setup_ticket(cli)
    path = next((cli.root / "chitty/tasks").glob("TASK-1--*.md"))
    path.write_text(parse(path.read_text()).with_field("status", before).render())
    git(cli.root, "add", "--all")
    git(cli.root, "commit", "--quiet", "-m", "prepare")
    recall.write_mark(cli.root, "TASK-1", "Try again", "person", datetime.now(UTC))
    if via_mcp:
        with pytest.raises(ChittyError) as error:
            mcp.edit("TASK-1", status=after, note="Reviewed:")
        message = str(error.value)
    else:
        message = cli.run("edit", "TASK-1", "-s", after, exit_code=1).output
    assert all(
        text in message for text in ("person", "Try again", "work is kept", "commit and stop")
    )
    assert cli.json("show", "TASK-1")["status"] == before
    recall.mark_path(cli.root, "TASK-1").unlink()
    if via_mcp:
        mcp.edit("TASK-1", status=after, note="Reviewed:")
    else:
        cli.run("edit", "TASK-1", "-s", after)
    assert cli.json("show", "TASK-1")["status"] == after


def test_atomic_recall_mark(cli: CliRepo) -> None:
    setup_ticket(cli)
    barrier = Barrier(2)

    def request(actor: str) -> subprocess.CompletedProcess[str]:
        barrier.wait()
        return subprocess.run(
            [
                str(Path(sys.executable).parent / "chitty"),
                "edit",
                "TASK-1",
                "--recall",
                "--note",
                actor,
            ],
            cwd=cli.root,
            env={**os.environ, "CHITTY_ACTOR": actor},
            capture_output=True,
            text=True,
            check=False,
        )

    with (
        locks.run_lock(cli.root, "TASK-1", actor="worker", mode="work"),
        ThreadPoolExecutor(max_workers=2) as executor,
    ):
        results = dict(zip(("first", "second"), executor.map(request, ("first", "second"))))
    winners = [actor for actor, result in results.items() if result.returncode == 0]
    assert len(winners) == 1, results
    winner = winners[0]
    loser = "second" if winner == "first" else "first"
    assert results[loser].returncode == 1
    mark = recall.read_mark(cli.root, "TASK-1") or ""
    assert mark.endswith(f" {winner}\n\n{winner}\n")
    assert mark.strip() in results[loser].stdout + results[loser].stderr


def test_write_mark_refuses_existing_mark(cli: CliRepo) -> None:
    """A second mark fails at the atomic link and keeps the first, whatever the timing.

    `test_atomic_recall_mark` reaches this path only when both writers pass the
    earlier check together, so it covers it only some of the time.
    """
    setup_ticket(cli)
    when = datetime(2026, 1, 1, tzinfo=UTC)
    recall.write_mark(cli.root, "TASK-1", "First", "first", when)
    with pytest.raises(ChittyError, match="already has a pending recall") as error:
        recall.write_mark(cli.root, "TASK-1", "Second", "second", when)
    assert "First" in str(error.value)
    assert recall.read_mark(cli.root, "TASK-1") == "### 2026-01-01T00:00:00Z first\n\nFirst\n"
    assert [p.name for p in recall.mark_path(cli.root, "TASK-1").parent.iterdir()] == ["TASK-1"]


def test_recall_refusals(cli: CliRepo) -> None:
    setup_ticket(cli)
    assert "one note" in cli.run("edit", "TASK-1", "--recall", exit_code=2).output
    assert (
        "one note"
        in cli.run("edit", "TASK-1", "--recall", "--note", "a", "--note", "b", exit_code=2).output
    )
    assert (
        "other options"
        in cli.run("edit", "TASK-1", "--recall", "--note", "a", "--title", "b", exit_code=2).output
    )
    path = next((cli.root / "chitty/tasks").glob("TASK-1--*.md"))
    for status, expected in (("dropped", "dropped"), ("done", "revert")):
        path.write_text(parse(path.read_text()).with_field("status", status).render())
        git(cli.root, "add", "--all")
        git(cli.root, "commit", "--quiet", "-m", status)
        assert (
            expected in cli.run("edit", "TASK-1", "--recall", "--note", "Why", exit_code=1).output
        )


@pytest.mark.parametrize("session_kind", ["new", "interrupted", "answered"])
@pytest.mark.parametrize("exit_code", [0, 1])
def test_planning_applies_recall_on_exit(runner, session_kind, exit_code, capsys):
    import yaml

    directory = runner.root / ".git/chitty/plan"
    script = runner.tmp / "recall_agent.py"
    script.write_text(
        "import os, pathlib, subprocess, sys\n"
        f"root = {str(runner.root)!r}\n"
        f"directory = pathlib.Path({str(directory)!r})\n"
        "env = dict(os.environ, CHITTY_ACTOR='recaller')\n"
        "subprocess.run(['chitty', 'edit', 'TASK-1', '--recall', '--note', 'Reconsider'], "
        "cwd=root, env=env, check=True)\n"
        "(directory / 'TASK-2.yaml').write_text('split-off')\n"
        f"sys.exit({exit_code})\n"
    )
    config = runner.root / "chitty.toml"
    config.write_text(
        'cold_read_command = "true {prompt}"\n'
        + config.read_text()
        + f'\n[plan_commands]\nstart = "{sys.executable} {script} {{session}} {{prompt}}"\n'
        + f'resume = "{sys.executable} {script} {{session}} {{prompt}}"\n'
    )
    runner.git("add", "chitty.toml")
    runner.git("commit", "-m", "configure planning")
    runner.run("add", "Plan this", "-s", "to-plan", "-d", "Plan it")
    if session_kind != "new":
        runner.run("edit", "TASK-1", "-s", "planning")
        tree = runner.tmp / "plan-loop-task-1"
        git(runner.root, "worktree", "add", "-b", "plan/loop-task-1", str(tree))
        directory.mkdir(parents=True, exist_ok=True)
        saved: dict[str, object] = {"id": "TASK-1", "session": "session", "cwd": str(tree)}
        (directory / "TASK-1.session").write_text(yaml.safe_dump(saved))
        if session_kind == "answered":
            saved.update(
                outcome="questions",
                problem="P",
                solution="S",
                why="W",
                changes="C",
                cold_read="Passed",
                questions=["Why?"],
                answers=["Because"],
            )
            (directory / "TASK-1.yaml").write_text(yaml.safe_dump(saved))
    planning.run_plan(Repo.open(runner.root))
    assert "recalled" in capsys.readouterr().out
    data = runner.json("show", "TASK-1")
    assert data["status"] == "planning" and data["owner"] == "recaller"
    assert "Reconsider" in data["notes"] and "Planning worktree kept:" in data["notes"]
    tree = Path(data["notes"].split("Planning worktree kept: `", 1)[1].split("`", 1)[0])
    assert tree.is_dir()
    assert not (directory / "TASK-1.yaml").exists()
    assert not (directory / "TASK-1.session").exists()
    assert (directory / "TASK-2.yaml").read_text() == "split-off"
    assert recall.read_mark(runner.root, "TASK-1") is None


@pytest.mark.parametrize("obstacle", ["locked", "dirty"])
def test_planning_recall_not_applied(runner, obstacle, capsys, monkeypatch):
    from contextlib import ExitStack

    directory = runner.root / ".git/chitty/plan"
    tree = runner.tmp / "worker"
    script = runner.tmp / "recall_agent.py"
    script.write_text(
        "import os, pathlib, subprocess\n"
        f"root = {str(runner.root)!r}\n"
        f"tree = pathlib.Path({str(tree)!r})\n"
        "env = dict(os.environ, CHITTY_ACTOR='recaller')\n"
        "subprocess.run(['chitty', 'edit', 'TASK-1', '--recall', '--note', 'Reconsider'], "
        "cwd=root, env=env, check=True)\n"
        + (
            "subprocess.run(['git', 'worktree', 'add', '-b', 'task-1', str(tree)], "
            "cwd=root, check=True)\n(tree / 'dirty').write_text('work')\n"
            if obstacle == "dirty"
            else ""
        )
    )
    config = runner.root / "chitty.toml"
    config.write_text(
        'cold_read_command = "true {prompt}"\n'
        + config.read_text()
        + f'\n[plan_commands]\nstart = "{sys.executable} {script} {{session}} {{prompt}}"\n'
        + f'resume = "{sys.executable} {script} {{session}} {{prompt}}"\n'
    )
    runner.git("add", "chitty.toml")
    runner.git("commit", "-m", "configure planning")
    runner.run("add", "Plan this", "-s", "to-plan", "-d", "Plan it")
    with ExitStack() as stack:
        if obstacle == "locked":
            lock = runner.root / ".git/chitty/run/TASK-1.lock"
            lock.parent.mkdir(parents=True, exist_ok=True)
            original = planning.check_agent_recall

            def acquire_after_agent(main, task_id):
                holder = stack.enter_context(
                    subprocess.Popen(
                        [
                            sys.executable,
                            "-c",
                            (
                                "import fcntl,sys; f=open(sys.argv[1], 'a'); "
                                "fcntl.flock(f, fcntl.LOCK_EX); "
                                "print('ready', flush=True); sys.stdin.read()"
                            ),
                            str(lock),
                        ],
                        stdin=subprocess.PIPE,
                        stdout=subprocess.PIPE,
                        text=True,
                    )
                )
                assert holder.stdout is not None and holder.stdout.readline().strip() == "ready"
                assert holder.stdin is not None
                stack.callback(holder.stdin.close)
                original(main, task_id)

            monkeypatch.setattr(planning, "check_agent_recall", acquire_after_agent)
            planning.run_plan(Repo.open(runner.root))
            assert "left for the next run" in capsys.readouterr().out
        else:
            with pytest.raises(ChittyError, match=str(tree)):
                planning.run_plan(Repo.open(runner.root))
    assert recall.read_mark(runner.root, "TASK-1") is not None
    saved = directory / "TASK-1.session"
    assert saved.exists()
    import yaml

    assert Path(yaml.safe_load(saved.read_text())["cwd"]).is_dir()
    assert runner.json("show", "TASK-1")["status"] == "planning"
