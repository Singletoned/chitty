from pathlib import Path

import pytest

from chitty import locks
from chitty.git import rebase_in_progress
from chitty.run import RunInterrupted
from tests.conftest import RunnerRepo
from tests.support import git


def configure(runner: RunnerRepo, setup: str | None) -> None:
    config = runner.root / "chitty.toml"
    replacement = f'setup = "{setup}"' if setup else ""
    config.write_text(config.read_text().replace('setup = "true"', replacement))
    runner.git("add", "chitty.toml")
    runner.git("commit", "--quiet", "-m", "configure setup")


@pytest.mark.parametrize("kind", ["task", "plan", "hotfix"])
def test_warns_about_uncommitted_main_files(runner: RunnerRepo, kind: str) -> None:
    if kind == "task":
        runner.ticket()
    tracked = runner.root / "tracked.txt"
    tracked.write_text("original\n")
    runner.git("add", "tracked.txt")
    runner.git("commit", "-m", "add tracked file")
    tracked.write_text("changed\n")
    (runner.root / "untracked.txt").write_text("new\n")
    name = "1" if kind == "task" else "x"
    result = runner.run("worktree", kind, name)
    assert result.stdout == f"{runner.root / '.worktrees' / f'{kind}-{name}'}\n"
    assert result.stderr.startswith("warning:")
    assert "`tracked.txt`" in result.stderr
    assert "`untracked.txt`" in result.stderr
    assert "uncommitted in the main checkout" in result.stderr
    assert "will not be in the worktree" in result.stderr


def test_plan_worktrees_ignore_tmp(runner: RunnerRepo) -> None:
    runner.run("worktree", "plan", "first")
    path = runner.root / ".worktrees/plan-first"
    (path / "tmp").mkdir()
    (path / "tmp/scratch.txt").write_text("scratch\n")
    assert git(path, "status", "--porcelain") == ""
    exclude = Path(runner.git("rev-parse", "--git-path", "info/exclude"))
    if not exclude.is_absolute():
        exclude = runner.root / exclude
    before = exclude.read_text()
    runner.run("worktree", "plan", "second")
    assert exclude.read_text() == before
    assert before.splitlines().count("/tmp/") == 1


def test_clean_main_gives_no_warning(runner: RunnerRepo) -> None:
    result = runner.run("worktree", "plan", "x")
    assert result.stderr == ""


@pytest.mark.parametrize("linked", [False, True])
@pytest.mark.parametrize("setup", [True, False])
def test_task_creates_and_sets_up(
    runner: RunnerRepo, monkeypatch: pytest.MonkeyPatch, linked: bool, setup: bool
) -> None:
    configure(runner, "touch prepared" if setup else None)
    runner.ticket()
    monkeypatch.setenv("CHITTY_ACTOR", "agent-a")
    if linked:
        other = runner.tmp / "other"
        runner.git("worktree", "add", "-b", "other", str(other), "main")
        monkeypatch.chdir(other)
    path = runner.root / ".worktrees/task-1"
    result = runner.run("worktree", "task", "1")
    assert result.stdout == f"{path}\n"
    assert git(path, "rev-parse", "HEAD^") == runner.git("rev-parse", "main")
    assert (path / "prepared").exists() == setup


def test_task_reuses_branch_and_worktree(runner: RunnerRepo) -> None:
    configure(runner, "touch prepared")
    runner.ticket()
    runner.git("switch", "-c", "task-1")
    runner.git("commit", "--allow-empty", "-m", "work")
    head = runner.git("rev-parse", "HEAD")
    runner.git("switch", "main")
    path = runner.root / ".worktrees/task-1"
    for _ in range(2):
        assert runner.run("worktree", "task", "1").stdout == f"{path}\n"
        assert git(path, "rev-parse", "HEAD^") == head
        assert (path / "prepared").exists()
        (path / "prepared").unlink()


@pytest.mark.parametrize("status", ["todo", "doing", "blocked", "error"])
def test_task_claims_ticket(
    runner: RunnerRepo, monkeypatch: pytest.MonkeyPatch, status: str
) -> None:
    runner.ticket()
    if status != "todo":
        runner.run("edit", "1", "-s", status, "--note", "Test state")
    if status != "todo":
        runner.run("edit", "1", "--owner", "previous")
    before = runner.json("show", "1")
    monkeypatch.setenv("CHITTY_ACTOR", "agent-a")
    runner.run("worktree", "task", "1")
    monkeypatch.chdir(runner.root / ".worktrees/task-1")
    after = runner.json("show", "1")
    if status in ("todo", "doing"):
        assert after["status"] == "doing"
        assert after["owner"] == "agent-a"
        monkeypatch.chdir(runner.root)
        result = runner.run("next", exit_code=3)
        assert "1 owned" in result.stderr
    else:
        assert after["status"] == before["status"]
        assert after["owner"] == before["owner"]


def test_task_without_actor_changes_nothing(
    runner: RunnerRepo, monkeypatch: pytest.MonkeyPatch
) -> None:
    runner.ticket()
    monkeypatch.delenv("CHITTY_ACTOR")
    branches = runner.git("branch", "--list")
    worktrees = runner.git("worktree", "list", "--porcelain")
    result = runner.run("worktree", "task", "1", exit_code=1)
    assert "cannot determine actor" in result.stderr
    assert runner.git("branch", "--list") == branches
    assert runner.git("worktree", "list", "--porcelain") == worktrees


def test_task_rebases_reused_branch(runner: RunnerRepo) -> None:
    runner.ticket()
    runner.git("switch", "-c", "task-1")
    (runner.root / "work.txt").write_text("work\n")
    runner.git("add", "work.txt")
    runner.git("commit", "-m", "work")
    runner.git("switch", "main")
    runner.git("commit", "--allow-empty", "-m", "main advances")
    path = runner.root / ".worktrees/task-1"
    runner.run("worktree", "task", "1")
    git(path, "merge-base", "--is-ancestor", "main", "HEAD")
    assert (path / "work.txt").read_text() == "work\n"


def test_task_resolves_own_ticket_conflict(runner: RunnerRepo) -> None:
    runner.ticket()
    ticket = next((runner.root / "chitty/tasks").glob("TASK-1--*.md"))
    runner.git("switch", "-c", "task-1")
    ticket.write_text(ticket.read_text().replace("Description.", "Branch description."))
    runner.git("commit", "-am", "branch description")
    runner.git("switch", "main")
    ticket.write_text(ticket.read_text().replace("Description.", "Main description."))
    runner.git("commit", "-am", "main description")
    path = runner.root / ".worktrees/task-1"
    runner.run("worktree", "task", "1")
    git(path, "merge-base", "--is-ancestor", "main", "HEAD")
    assert not rebase_in_progress(path)
    text = (path / ticket.relative_to(runner.root)).read_text()
    assert "Branch description." in text
    assert "Main description." not in text


def test_task_stops_on_rebase_conflict(runner: RunnerRepo) -> None:
    configure(runner, "touch prepared")
    runner.ticket()
    (runner.root / "conflict.txt").write_text("original\n")
    runner.git("add", "conflict.txt")
    runner.git("commit", "-m", "base")
    runner.git("switch", "-c", "task-1")
    (runner.root / "conflict.txt").write_text("work\n")
    runner.git("commit", "-am", "work")
    runner.git("switch", "main")
    (runner.root / "conflict.txt").write_text("main\n")
    runner.git("commit", "-am", "main")
    path = runner.root / ".worktrees/task-1"
    result = runner.run("worktree", "task", "1", exit_code=1)
    assert str(path) in result.stderr
    assert "git rebase --continue" in result.stderr
    assert "git rebase --abort" in result.stderr
    assert rebase_in_progress(path)
    assert not (path / "prepared").exists()
    assert "unfinished rebase" in runner.run("worktree", "task", "1", exit_code=1).stderr


@pytest.mark.parametrize("case", ["done", "dropped", "archived", "unknown", "locked"])
def test_task_refuses(runner: RunnerRepo, case: str) -> None:
    runner.ticket()
    ticket = next((runner.root / "chitty/tasks").glob("TASK-1--*.md"))
    if case in ("done", "dropped"):
        ticket.write_text(ticket.read_text().replace("status: todo", f"status: {case}"))
    elif case == "archived":
        archive = runner.root / "chitty/tasks/archive"
        archive.mkdir(exist_ok=True)
        ticket.rename(archive / ticket.name)
    runner.git("add", "-A")
    runner.git("commit", "--quiet", "--allow-empty", "-m", "ticket state")
    branches = runner.git("branch", "--list")
    worktrees = runner.git("worktree", "list", "--porcelain")
    name = "999" if case == "unknown" else "1"
    if case == "locked":
        with locks.run_lock(runner.root, "TASK-1", actor="other", mode="work"):
            result = runner.run("worktree", "task", name, exit_code=1)
    else:
        result = runner.run("worktree", "task", name, exit_code=1)
    expected = {"unknown": "no task", "locked": "being run"}.get(case, case)
    assert expected in result.stderr
    assert not result.stdout
    assert runner.git("branch", "--list") == branches
    assert runner.git("worktree", "list", "--porcelain") == worktrees


def test_task_creates_branch_for_review(runner: RunnerRepo) -> None:
    runner.ticket()
    ticket = next((runner.root / "chitty/tasks").glob("TASK-1--*.md"))
    ticket.write_text(ticket.read_text().replace("status: todo", "status: review"))
    runner.git("add", str(ticket))
    runner.git("commit", "--quiet", "-m", "ticket in review")

    result = runner.run("worktree", "task", "1")

    path = runner.root / ".worktrees/task-1"
    assert result.stdout.strip() == str(path)
    assert runner.git("-C", str(path), "branch", "--show-current").strip() == "task-1"


def test_setup_interrupt_exits_130(runner: RunnerRepo, monkeypatch: pytest.MonkeyPatch) -> None:
    runner.ticket()

    def interrupt(command: str, worktree: Path, timeout: int) -> None:
        raise RunInterrupted("setup")

    monkeypatch.setattr("chitty.run._setup", interrupt)
    result = runner.run("worktree", "task", "1", exit_code=130)
    assert result.stdout == ""
    assert "interrupted during setup" in result.stderr


def test_setup_failure_keeps_worktree(runner: RunnerRepo) -> None:
    configure(runner, "false")
    runner.ticket()
    path = runner.root / ".worktrees/task-1"
    result = runner.run("worktree", "task", "1", exit_code=1)
    assert result.stdout == ""
    assert str(path) in result.stderr
    assert "status 1" in result.stderr
    assert path.exists()


@pytest.mark.parametrize("kind", ["plan", "hotfix"])
def test_named_creates_and_sets_up(
    runner: RunnerRepo, monkeypatch: pytest.MonkeyPatch, kind: str
) -> None:
    configure(runner, "touch prepared")
    other = runner.tmp / "other"
    runner.git("worktree", "add", "-b", "other", str(other), "main")
    monkeypatch.chdir(other)
    path = runner.root / f".worktrees/{kind}-x"
    result = runner.run("worktree", kind, "x")
    assert result.stdout == f"{path}\n"
    assert git(path, "branch", "--show-current") == f"{kind}/x"
    assert git(path, "rev-parse", "HEAD") == runner.git("rev-parse", "main")
    assert (path / "prepared").exists()


@pytest.mark.parametrize("kind", ["plan", "hotfix"])
@pytest.mark.parametrize("name", ["existing", "a/b", "a..b"])
def test_named_refuses(runner: RunnerRepo, kind: str, name: str) -> None:
    runner.git("branch", f"{kind}/existing")
    branches = runner.git("branch", "--list")
    worktrees = runner.git("worktree", "list", "--porcelain")
    result = runner.run("worktree", kind, name, exit_code=1)
    assert name in result.stderr
    assert not result.stdout
    assert runner.git("branch", "--list") == branches
    assert runner.git("worktree", "list", "--porcelain") == worktrees


@pytest.mark.parametrize("ref", [None, "HEAD", "main~1", "annotated"])
def test_detached_creates_and_sets_up(
    runner: RunnerRepo, monkeypatch: pytest.MonkeyPatch, ref: str | None
) -> None:
    configure(runner, "touch prepared")
    runner.git("tag", "-a", "annotated", "-m", "tag", "main~1")
    other = runner.tmp / "other"
    runner.git("worktree", "add", "-b", "other", str(other), "main")
    git(other, "commit", "--allow-empty", "-m", "ahead")
    expected = git(other, "rev-parse", f"{ref or 'main'}^{{commit}}")
    branches = runner.git("branch", "--list")
    monkeypatch.chdir(other)
    path = runner.root / ".worktrees/detached-x"
    args = ("--at", ref) if ref is not None else ()
    result = runner.run("worktree", "detached", "x", *args)
    assert result.stdout == f"{path}\n"
    assert git(path, "branch", "--show-current") == ""
    assert git(path, "rev-parse", "HEAD") == expected
    assert (path / "prepared").exists()
    assert runner.git("branch", "--list") == branches


def test_detached_reuses_matching_worktree(runner: RunnerRepo) -> None:
    configure(runner, "touch prepared")
    path = runner.root / ".worktrees/detached-x"
    first = runner.run("worktree", "detached", "x", "--at", "main~1")
    worktrees = runner.git("worktree", "list", "--porcelain")
    (path / "prepared").unlink()
    (path / "uncommitted").write_text("keep me")
    second = runner.run("worktree", "detached", "x", "--at", "main~1")
    assert first.stdout == second.stdout == f"{path}\n"
    assert (path / "prepared").exists()
    assert (path / "uncommitted").read_text() == "keep me"
    assert runner.git("worktree", "list", "--porcelain") == worktrees


@pytest.mark.parametrize("state", ["older", "branch"])
def test_detached_refuses_mismatched_worktree(runner: RunnerRepo, state: str) -> None:
    runner.git("commit", "--allow-empty", "-m", "advance main")
    path = runner.root / ".worktrees/detached-x"
    args = ("--at", "main~1") if state == "older" else ()
    runner.run("worktree", "detached", "x", *args)
    if state == "branch":
        git(path, "switch", "-c", "side")
    head = git(path, "rev-parse", "HEAD")
    branch = git(path, "branch", "--show-current")
    result = runner.run("worktree", "detached", "x", exit_code=1)
    assert not result.stdout
    assert str(path) in result.stderr
    assert "git worktree remove --force" in result.stderr
    assert git(path, "rev-parse", "HEAD") == head
    assert git(path, "branch", "--show-current") == branch


@pytest.mark.parametrize(
    ("args", "message", "exit_code"),
    [
        (("detached", "a/b"), "a/b", 1),
        (("detached", "x", "--at", "nope"), "nope", 1),
        (("detached", "x", "--at=-x"), "-x", 1),
        *(((kind, "x", "--at", "main"), "--at", 2) for kind in ("task", "plan", "hotfix")),
    ],
)
def test_detached_refuses(
    runner: RunnerRepo, args: tuple[str, ...], message: str, exit_code: int
) -> None:
    branches = runner.git("branch", "--list")
    worktrees = runner.git("worktree", "list", "--porcelain")
    result = runner.run("worktree", *args, exit_code=exit_code)
    assert not result.stdout
    assert message in result.stderr
    assert runner.git("branch", "--list") == branches
    assert runner.git("worktree", "list", "--porcelain") == worktrees


def test_detached_refuses_empty_directory(runner: RunnerRepo) -> None:
    path = runner.root / ".worktrees/detached-x"
    path.mkdir(parents=True)
    result = runner.run("worktree", "detached", "x", exit_code=1)
    assert not result.stdout
    assert str(path) in result.stderr
    assert not list(path.iterdir())


def test_detached_setup_failure_keeps_worktree(runner: RunnerRepo) -> None:
    configure(runner, "false")
    path = runner.root / ".worktrees/detached-x"
    result = runner.run("worktree", "detached", "x", exit_code=1)
    assert not result.stdout
    assert str(path) in result.stderr
    assert path.exists()
