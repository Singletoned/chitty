import asyncio
import io
import json
import os
import stat
import subprocess
import sys
import tomllib
from collections.abc import Callable, Iterator
from contextlib import redirect_stderr
from dataclasses import dataclass, field
from pathlib import Path
from unittest.mock import patch
from uuid import UUID

import pytest
from mcp.server.mcpserver.exceptions import ToolError
from mcp_types import CallToolResult

from chitty import store
from chitty.config import CHITTY_VERSION
from chitty.errors import ChittyError
from chitty.ids import TaskId
from chitty.inbox import suggest
from chitty.mcp import create_server
from chitty.run import _record_usage, run_loop, session_marker
from chitty.store import Repo, guide, next_action, ticket_action
from tests.conftest import CliRepo
from tests.support import ticket_file


@dataclass
class NextRepo(CliRepo):
    """The `cli` repository plus the helpers and cleanups `TestNext` shared."""

    cleanups: list[Callable[[], object]] = field(default_factory=list)

    def add_cleanup(self, function: Callable[..., object], *args: object) -> None:
        self.cleanups.append(lambda: function(*args))

    def install_fake_pi(self, body: str) -> None:
        fake = self.root / "bin" / "pi"
        fake.parent.mkdir(exist_ok=True)
        fake.write_text("#!" + sys.executable + "\n" + body)
        fake.chmod(fake.stat().st_mode | stat.S_IXUSR)
        environment = patch.dict(
            os.environ, {"PATH": f"{fake.parent}:{os.environ.get('PATH', '')}"}
        )
        environment.start()
        self.add_cleanup(environment.stop)

    def add(self, title: str, *, status: str = "todo", **fields: object) -> str:
        args = ["add", title, "-d", "Description.", "-s", status]
        if priority := fields.get("priority"):
            args.extend(["--priority", str(priority)])
        labels = fields.get("labels", [])
        assert isinstance(labels, list)
        for label in labels:
            args.extend(["-l", str(label)])
        if owner := fields.get("owner"):
            args.extend(["--owner", str(owner)])
        depends_on = fields.get("depends_on", [])
        assert isinstance(depends_on, list)
        for dependency in depends_on:
            args.extend(["--depends-on", str(dependency)])
        context = fields.get("context")
        if context:
            prefix = tomllib.loads((self.root / "chitty.toml").read_text())["contexts"][context][
                "prefix"
            ]
            task_id = f"{prefix}-1"
            ticket_file(
                self.root,
                str(context),
                task_id,
                "Description.",
                title=title,
                status=status,
                priority=str(priority) if priority else None,
                labels=labels,
                owner=str(owner) if owner else None,
                depends_on=depends_on,
            )
            return task_id
        return self.json(*args)["id"]

    def commit_done_tickets_on_main(self, count: int) -> list[str]:
        config = self.root / "chitty.toml"
        config.write_text(
            config.read_text().replace("autocommit = false", "autocommit = false\nreview = false")
        )
        done = [self.add(f"Done {number}", status="done") for number in range(count)]
        self.git("init", "--quiet")
        self.git("branch", "-M", "main")
        self.git("config", "user.email", "test@example.com")
        self.git("config", "user.name", "test")
        self.git("add", "--all")
        self.git("commit", "--quiet", "-m", "setup")
        return done

    def git(self, *args: str) -> str:
        return subprocess.run(
            ["git", *args], cwd=self.root, capture_output=True, text=True, check=True
        ).stdout

    def check_project(self, check: str) -> None:
        """Set up a git repository whose configured check runs `check`."""
        (self.root / "chitty.toml").write_text(
            (self.root / "chitty.toml")
            .read_text()
            .replace('check = "true"', f"check = {json.dumps(check)}")
            .replace("autocommit = false", 'autocommit = true\nsetup = "true"')
        )
        self.git("init", "--quiet")
        self.git("branch", "-M", "main")
        self.git("config", "user.email", "test@example.com")
        self.git("config", "user.name", "Test")

    def write_failing_checker(self) -> None:
        checker = self.root / "check.py"
        checker.write_text(
            "for number in range(1, 26): print(f'check line {number}')\nraise SystemExit(1)\n"
        )
        self.check_project(f"{sys.executable} {checker}")

    def commit_ticket(self, title: str, status: str) -> None:
        self.add(title, status=status)
        self.git("add", "--all")
        self.git("commit", "--quiet", "-m", "setup")

    def assert_saved_main_check(self, result, worktree):
        paths = list((self.root / ".git/chitty/run").glob("TASK-1-*.log"))
        assert len(paths) == 1
        run_log = paths[0]
        check_log = worktree / ".chitty/check.log"
        output = check_log.read_bytes()
        assert run_log.read_bytes() == output
        qualified = ".worktrees/task-1/.chitty/check.log"
        detail = f"check exited with status 1; output in `{qualified}`"
        assert detail in result.stderr
        assert str(run_log) in result.stderr
        assert "\n".join(output.decode().splitlines()[-30:]) in result.stderr
        check_log.write_bytes(b"overwritten\n")
        assert run_log.read_bytes() == output
        check_log.write_bytes(output)
        return detail


@pytest.fixture
def next_repo(cli: CliRepo) -> Iterator[NextRepo]:
    # Tests write to `os.environ` directly; restore the whole environment after each one.
    with patch.dict(os.environ):
        repo = NextRepo(cli.tmp, cli.root, cli.config_home)
        yield repo
        for cleanup in reversed(repo.cleanups):
            cleanup()


def test_eventual_queue_from_repo(next_repo: NextRepo):
    a = next_repo.add("A")
    b = next_repo.add("B", depends_on=[a])
    d = next_repo.add("D", status="to-plan")
    next_repo.add("C", depends_on=[d])
    next_repo.add("E", owner="human")
    assert [str(task.id) for task in store.eventual_queue(Repo.open(next_repo.root))] == [a, b]


def test_empty_queue_names_chain_end(next_repo: NextRepo):
    approval = next_repo.add("Approval", status="to-approve")
    middle = next_repo.add("Middle", depends_on=[approval])
    next_repo.add("Waiting", depends_on=[middle])
    stderr = next_repo.run("next", exit_code=3).stderr
    assert f"{approval} (to-approve) blocks 2" in stderr
    assert middle not in stderr
    assert "1 to approve" in stderr


def test_selection_order_and_exclusions(next_repo: NextRepo, subtests: pytest.Subtests):
    """`next_action` ranks review before work, doing before todo, bugs first, then priority (unset
    between medium and low), then ID.
    """
    cases = (
        (
            "review before all work",
            (("Todo", {}), ("Review", {"status": "review"})),
            ("review", "TASK-2"),
        ),
        (
            "doing before todo",
            (("Todo", {}), ("Doing", {"status": "doing"})),
            ("work", "TASK-2"),
        ),
        (
            "bug before higher priority",
            (("High", {"priority": "high"}), ("Bug", {"labels": ["bug"], "priority": "low"})),
            ("work", "TASK-2"),
        ),
        (
            "status before bug",
            (("Bug", {"labels": ["bug"]}), ("Review", {"status": "review"})),
            ("review", "TASK-2"),
        ),
        (
            "priority within bugs",
            (
                ("Bug low", {"labels": ["bug"], "priority": "low"}),
                ("Bug high", {"labels": ["bug"], "priority": "high"}),
            ),
            ("work", "TASK-2"),
        ),
        (
            "priority before identifier",
            (("Low", {"priority": "low"}), ("High", {"priority": "high"})),
            ("work", "TASK-2"),
        ),
        (
            "unset priority before low",
            (("Low", {"priority": "low"}), ("Unset", {})),
            ("work", "TASK-2"),
        ),
        (
            "medium priority before unset",
            (("Unset", {}), ("Medium", {"priority": "medium"})),
            ("work", "TASK-2"),
        ),
    )
    for name, tasks, expected in cases:
        with subtests.test(name):
            try:
                for title, fields in tasks:
                    options = dict(fields)
                    status = options.pop("status", "todo")
                    assert isinstance(status, str)
                    next_repo.add(title, status=status, **options)
                action = next_action(Repo.open(next_repo.root))
                assert (action.mode, str(action.id)) == expected
            finally:
                for path in (next_repo.root / "chitty/tasks").glob("*.md"):
                    path.unlink()


def test_configured_job_order_and_omitted_status(next_repo: NextRepo):
    """`job_order` reorders statuses and statuses it leaves out are never chosen, so a project
    controls what runners take.
    """
    next_repo.add("Review", status="review")
    todo = next_repo.add("Todo")
    config = next_repo.root / "chitty.toml"
    config.write_text(
        config.read_text().replace(
            "autocommit = false", 'job_order = ["todo", "review"]\nautocommit = false'
        )
    )
    assert str(next_action(Repo.open(next_repo.root)).id) == todo
    config.write_text(config.read_text().replace('["todo", "review"]', '["todo"]'))
    for path in (next_repo.root / "chitty/tasks").glob("*.md"):
        if path.name.startswith(f"{todo}--"):
            path.unlink()
    with pytest.raises(ChittyError, match="no next ticket"):
        next_action(Repo.open(next_repo.root))


def test_numeric_id_ordering_and_unmet_active_dependency(next_repo: NextRepo):
    """Active tickets wait for dependencies, then review takes precedence over ready work."""
    for number in range(1, 13):
        next_repo.add(f"Task {number}", status="blocked" if number < 9 else "todo")
    assert str(next_action(Repo.open(next_repo.root)).id) == "TASK-9"
    config = next_repo.root / "chitty.toml"
    config.write_text(
        config.read_text().replace("autocommit = false", "autocommit = false\nreview = false")
    )
    dependency = next_repo.add("Dependency", status="blocked")
    doing = next_repo.add("Started", status="doing", depends_on=[dependency])
    review = next_repo.add("Reviewing", status="review", depends_on=[dependency])
    listed = next_repo.json("list", "--json")
    by_id = {task["id"]: task for task in listed}
    assert by_id[doing]["skipped"].startswith("🔗")
    assert by_id[review]["skipped"].startswith("🔗")
    assert str(next_action(Repo.open(next_repo.root)).id) == "TASK-9"
    next_repo.run("edit", dependency, "-s", "done")
    assert str(next_action(Repo.open(next_repo.root)).id) == review


def test_selection_excludes_each_ineligible_ticket(next_repo: NextRepo, subtests: pytest.Subtests):
    """`next_action` skips backlog, blocked, done, human and waiting tickets, and counts done or
    archived dependencies as met.
    """
    config = next_repo.root / "chitty.toml"
    config.write_text(
        config.read_text().replace("[contexts.tasks]", "review = false\n\n[contexts.tasks]")
    )
    cases = (
        ("backlog", {"status": "backlog"}),
        ("blocked", {"status": "blocked"}),
        ("done", {"status": "done"}),
        ("human context", {"context": "human", "owner": "human"}),
        ("human owner", {"owner": "human"}),
    )
    for title, fields in cases:
        with subtests.test(title):
            fallback = next_repo.add("Fallback")
            next_repo.add(title, **fields)
            assert str(next_action(Repo.open(next_repo.root)).id) == fallback
            for path in (next_repo.root / "chitty").glob("*/*.md"):
                path.unlink()
    dependency = next_repo.add("Unfinished", status="blocked")
    fallback = next_repo.add("Fallback")
    next_repo.add("Waiting", depends_on=[dependency])
    assert str(next_action(Repo.open(next_repo.root)).id) == fallback
    for path in (next_repo.root / "chitty/tasks").glob("*.md"):
        path.unlink()
    completed = next_repo.add("Complete", status="done")
    ready = next_repo.add("Ready", depends_on=[completed])
    assert str(next_action(Repo.open(next_repo.root)).id) == ready
    for path in (next_repo.root / "chitty/tasks").glob("*.md"):
        path.unlink()
    archived = next_repo.add("Archived dependency")
    Repo.open(next_repo.root).archive(Repo.open(next_repo.root).resolve(archived))
    ready = next_repo.add("Ready after archive", depends_on=[archived])
    assert str(next_action(Repo.open(next_repo.root)).id) == ready


def test_unselected_owner_dependency_influences_ranking(next_repo: NextRepo):
    """A dependency ranks by the tickets it unblocks, even ones owned by another agent, so shared
    blockers are done first.
    """
    dependency = next_repo.add("Dependency", priority="low")
    next_repo.add("Agent-owned", owner="agent", priority="high", depends_on=[dependency])
    next_repo.add("Ready", priority="medium")
    assert str(next_action(Repo.open(next_repo.root)).id) == dependency


def test_todo_dependency_must_be_done_on_main(next_repo: NextRepo):
    """A dependency counts as done only once `done` is on `main`, and stays done after later edits,
    so work never builds on unlanded work.
    """
    config = next_repo.root / "chitty.toml"
    config.write_text(
        config.read_text().replace("autocommit = false", "autocommit = false\nreview = false")
    )
    dependency = next_repo.add("Dependency")
    waiting = next_repo.add("Waiting", depends_on=[dependency])
    next_repo.git("init", "--quiet")
    next_repo.git("branch", "-M", "main")
    next_repo.git("config", "user.email", "test@example.com")
    next_repo.git("config", "user.name", "test")
    next_repo.git("add", "--all")
    next_repo.git("commit", "--quiet", "-m", "setup")
    next_repo.git("branch", "task-1")
    next_repo.git("checkout", "--quiet", "task-1")
    next_repo.run("edit", dependency, "-s", "done")
    next_repo.git("add", "--all")
    next_repo.git("commit", "--quiet", "-m", "finish dependency")
    next_repo.git("checkout", "--quiet", "main")

    with pytest.raises(ChittyError, match="no next ticket"):
        next_action(Repo.open(next_repo.root))

    next_repo.git("merge", "--quiet", "task-1")
    next_repo.git("branch", "-D", "task-1")
    assert str(next_action(Repo.open(next_repo.root)).id) == waiting

    next_repo.git("checkout", "--quiet", "-b", "task-1")
    next_repo.run("edit", dependency, "--title", "Renamed dependency")
    next_repo.git("add", "--all")
    next_repo.git("commit", "--quiet", "-m", "rename dependency")
    next_repo.git("checkout", "--quiet", "main")
    next_repo.git("merge", "--quiet", "task-1")
    next_repo.git("branch", "-D", "task-1")
    assert str(next_action(Repo.open(next_repo.root)).id) == waiting


def test_dependency_check_parses_only_the_dependency(next_repo: NextRepo):
    """Checking a dependency parses only that ticket's file on `main`, so dependency checks stay
    cheap on large boards.
    """
    done = next_repo.commit_done_tickets_on_main(10)
    repo = Repo.open(next_repo.root)
    dependency_id = TaskId.parse(done[3])
    dependency = repo.find(dependency_id)
    with patch("chitty.store.parse", wraps=store.parse) as counted:
        assert store._dependency_is_done(repo, dependency_id, dependency)
    assert counted.call_count == 1


def test_malformed_other_ticket_on_main_does_not_break_a_dependency(next_repo: NextRepo):
    """A malformed ticket on `main` does not stop another dependency counting as done, so one bad
    file cannot stall the queue.
    """
    done = next_repo.commit_done_tickets_on_main(2)
    other = next((next_repo.root / "chitty/tasks").glob(f"{done[1]}--*.md"))
    good = other.read_text()
    repo = Repo.open(next_repo.root)
    dependency_id = TaskId.parse(done[0])
    dependency = repo.find(dependency_id)
    other.write_text("---\ntitle: [unclosed\n---\n")
    next_repo.git("commit", "--quiet", "--all", "-m", "break another ticket")
    other.write_text(good)
    assert store._dependency_is_done(repo, dependency_id, dependency)


def test_unmerged_archive_does_not_complete_dependency(next_repo: NextRepo):
    """Archiving a dependency on an unmerged branch does not complete it, so archiving cannot
    sidestep the landed-on-`main` rule.
    """
    config = next_repo.root / "chitty.toml"
    config.write_text(
        config.read_text().replace("autocommit = false", "autocommit = false\nreview = false")
    )
    dependency = next_repo.add("Dependency", status="blocked")
    waiting = next_repo.add("Waiting", depends_on=[dependency])
    next_repo.git("init", "--quiet")
    next_repo.git("branch", "-M", "main")
    next_repo.git("config", "user.email", "test@example.com")
    next_repo.git("config", "user.name", "test")
    next_repo.git("add", "--all")
    next_repo.git("commit", "--quiet", "-m", "setup")
    next_repo.git("branch", "task-1")
    next_repo.git("checkout", "--quiet", "task-1")
    next_repo.run("edit", dependency, "-s", "done")
    next_repo.run("archive", dependency)
    next_repo.git("add", "--all")
    next_repo.git("commit", "--quiet", "-m", "archive dependency")
    next_repo.git("checkout", "--quiet", "main")
    with pytest.raises(ChittyError, match="no next ticket"):
        next_action(Repo.open(next_repo.root))
    next_repo.git("merge", "--quiet", "task-1")
    next_repo.git("branch", "-D", "task-1")
    assert str(next_action(Repo.open(next_repo.root)).id) == waiting


def test_no_main_keeps_dependency_behavior_and_human_context_works(next_repo: NextRepo):
    """Without a `main` branch a `done` dependency still counts as met, so repositories without
    `main` can use dependencies.
    """
    config = next_repo.root / "chitty.toml"
    config.write_text(
        config.read_text().replace("autocommit = false", "autocommit = false\nreview = false")
    )
    dependency = next_repo.add("Dependency", status="done")
    waiting = next_repo.add("Waiting", depends_on=[dependency])
    human_dependency = next_repo.add("Human dependency", context="human", status="done")
    human_waiting = next_repo.add("Human waiting", depends_on=[human_dependency])
    next_repo.git("init", "--quiet", "-b", "trunk")
    next_repo.git("config", "user.email", "test@example.com")
    next_repo.git("config", "user.name", "test")
    next_repo.git("add", "--all")
    next_repo.git("commit", "--quiet", "-m", "setup")
    next_repo.git("branch", "task-99")
    repo = Repo.open(next_repo.root)
    assert str(next_action(repo).id) == waiting
    for task_id in (waiting, human_waiting):
        assert str(ticket_action(repo, repo.resolve(task_id)).id) == task_id


def test_cli_and_mcp_return_the_same_action(next_repo: NextRepo):
    """`chitty next` and the MCP `next` tool return the same action, so the front ends cannot
    diverge.
    """
    next_repo.add("Todo")
    cli = next_repo.json("next")
    result = asyncio.run(create_server(Path.cwd()).call_tool("next", {}))
    assert isinstance(result, CallToolResult)
    content = result.structured_content
    assert content is not None
    assert content.get("result", content) == cli


def test_explicit_ticket_action_validates_status_and_dependencies(
    next_repo: NextRepo, subtests: pytest.Subtests
):
    """`ticket_action` refuses blocked, human, waiting, archived and unknown tickets with a reason,
    so `--ticket` cannot start work `next` would skip.
    """
    cases = (
        ("blocked", {"status": "blocked"}, "status is blocked"),
        ("human owner", {"owner": "human"}, "owner is human"),
    )
    for title, fields, message in cases:
        with subtests.test(title):
            task_id = next_repo.add(title, **fields)
            with pytest.raises(ChittyError, match=message):
                ticket_action(Repo.open(next_repo.root), Repo.open(next_repo.root).resolve(task_id))
            path = next_repo.root / "chitty/tasks" / f"{task_id}--{title.lower().replace(' ', '-')}"
            path = path.with_suffix(".md")
            path.unlink()
    human_ticket = next_repo.add("Human ticket", context="human", owner="human")
    with pytest.raises(ChittyError, match="owner is human"):
        ticket_action(Repo.open(next_repo.root), Repo.open(next_repo.root).resolve(human_ticket))
    dependency = next_repo.add("Unfinished", status="blocked")
    for status in ("todo", "doing", "review"):
        waiting = next_repo.add(f"Waiting {status}", status=status, depends_on=[dependency])
        with pytest.raises(ChittyError, match="unfinished dependencies"):
            ticket_action(Repo.open(next_repo.root), Repo.open(next_repo.root).resolve(waiting))
    repo = Repo.open(next_repo.root)
    archived = next_repo.add("Archived")
    repo.archive(repo.resolve(archived))
    with pytest.raises(ChittyError, match="archived"):
        ticket_action(repo, repo.resolve(archived))
    with pytest.raises(ChittyError, match="unknown ticket"):
        ticket_action(repo, repo.resolve("99"))


def test_untestable_label_does_not_hold_review(next_repo: NextRepo):
    ticket = next_repo.add("Labelled untestable", status="review", labels=["untestable"])
    assert ticket in next_repo.run("next", "--mode", "review").stdout


def test_next_explains_empty_queue_on_stderr(next_repo: NextRepo):
    """An empty `next` explains on stderr what is waiting and on what, so a person can see why
    runners are idle.
    """
    first = next_repo.add("First blocker", status="blocked")
    second = next_repo.add("Second blocker", status="planning")
    next_repo.add("Waiting one", depends_on=[first, second])
    next_repo.add("Waiting two", depends_on=[first])
    human = next_repo.add("Human", owner="human")
    owned = next_repo.add("Owned", owner="claude")
    expected = (
        "no next ticket for --mode work\n"
        f"2 waiting: {first} (blocked) blocks 2, {second} (planning) blocks 1\n"
        f"1 human: {human}\n"
        f"1 owned: {owned} (claude)\n"
    )
    for extra in ((), ("--json",)):
        result = next_repo.run("next", "--mode", "work", *extra, exit_code=3)
        assert result.stdout == ""
        assert result.stderr == expected


def test_next_count_lists_the_queue(next_repo: NextRepo):
    a = next_repo.add("A")
    b = next_repo.add("B")
    c = next_repo.add("C")
    next_repo.add("D", depends_on=[a])
    assert next_repo.run("next", "--count", "5").stdout == (f"work {a} A\nwork {b} B\nwork {c} C\n")
    assert next_repo.json("next", "--count", "2") == [
        {"mode": "work", "id": a, "title": "A"},
        {"mode": "work", "id": b, "title": "B"},
    ]
    next_repo.run("next", "--count", "0", exit_code=2)
    result = next_repo.run("next", "--count", "5", "--mode", "review", exit_code=3)
    assert result.stderr == "no next ticket for --mode review\n"


def test_next_output_and_empty_queue(next_repo: NextRepo):
    """`next` prints `mode ID` or JSON, and an empty queue exits 3 without an `Error:` prefix, so
    loops can tell idle from failure.
    """
    for number in range(1, 12):
        next_repo.add(f"Blocked {number}", status="blocked")
    next_repo.add("Todo")
    assert next_repo.run("next").stdout == "work TASK-12\n"
    assert next_repo.run("next", "--json").stdout == '{\n  "mode": "work",\n  "id": "TASK-12"\n}\n'
    for path in (next_repo.root / "chitty/tasks").glob("*.md"):
        path.unlink()
    # An idle queue is not an error, so it gets no `Error:` prefix.
    result = next_repo.run("next", exit_code=3)
    assert result.stdout == ""
    assert result.stderr == "no next ticket\n"
    result = next_repo.run("next", "--json", exit_code=3)
    assert result.stdout == ""
    assert result.stderr == "no next ticket\n"
    with pytest.raises(ToolError, match="no next ticket"):
        asyncio.run(create_server(Path.cwd()).call_tool("next", {}))


def test_next_mode_selects_only_its_own_tickets(next_repo: NextRepo):
    """`--mode` limits `next` to work or review, and a broken reference in the other mode does not
    block it.
    """
    next_repo.add("Todo")
    review = next_repo.add("Review", status="review")
    doing = next_repo.add("Doing", status="doing")
    assert next_repo.run("next").stdout == f"review {review}\n"
    assert next_repo.run("next", "--mode", "review").stdout == f"review {review}\n"
    assert next_repo.run("next", "--mode", "work").stdout == f"work {doing}\n"
    assert next_repo.json("next", "--mode", "work") == {"mode": "work", "id": doing}
    assert "'work'" in next_repo.run("next", "--mode", "other", exit_code=2).stderr

    # A bad reference on a ticket in the other mode does not stop this mode.
    path = next((next_repo.root / "chitty/tasks").glob(f"{review}--*.md"))
    path.write_text(
        path.read_text().replace("status: review\n", "status: review\ndepends_on:\n  - TASK-99\n")
    )
    assert next_repo.run("next").stdout == f"work {doing}\n"
    assert next_repo.run("next", "--mode", "work").stdout == f"work {doing}\n"
    path.unlink()

    result = next_repo.run("next", "--mode", "review", exit_code=3)
    assert result.stdout == ""
    assert result.stderr == "no next ticket for --mode review\n"


def test_next_repeated_modes_include_both_modes(next_repo: NextRepo):
    """Repeated `--mode` options combine, and the empty-queue message names every mode asked for."""
    todo = next_repo.add("Todo")
    review = next_repo.add("Review", status="review")
    assert (
        next_repo.run("next", "--mode", "review", "--mode", "work").stdout == f"review {review}\n"
    )
    assert next_repo.run("next", "--mode", "work").stdout == f"work {todo}\n"
    for path in (next_repo.root / "chitty/tasks").glob("*.md"):
        path.unlink()
    result = next_repo.run("next", "--mode", "review", "--mode", "work", exit_code=3)
    assert result.stderr == "no next ticket for --mode review or work\n"


def test_owner_filter_reserves_work_and_review(next_repo: NextRepo):
    """Owned tickets go only to `--owner` with that name, in the CLI and MCP, so reserved work is
    not taken by others.
    """
    unowned = next_repo.add("Unowned")
    opus_todo = next_repo.add("Opus todo", owner="opus")
    opus_review = next_repo.add("Opus review", status="review", owner="opus")
    assert next_repo.run("next").stdout == f"work {unowned}\n"
    assert next_repo.run("next", "--mode", "work").stdout == f"work {unowned}\n"
    assert next_repo.run("next", "--owner", "opus").stdout == f"review {opus_review}\n"
    assert (
        next_repo.run("next", "--owner", "opus", "--mode", "work").stdout == f"work {opus_todo}\n"
    )
    result = asyncio.run(create_server(Path.cwd()).call_tool("next", {"owner": "opus"}))
    assert isinstance(result, CallToolResult)
    assert result.structured_content.get("result", result.structured_content) == {
        "mode": "review",
        "id": opus_review,
    }


def test_run_owner_refusals_happen_before_preflight(next_repo: NextRepo, subtests: pytest.Subtests):
    """`chitty run` refuses a human or empty `--owner`, or `--owner` with `--ticket`, before
    preflight, so the real mistake is reported.
    """
    for args, message in (
        (("--owner", "human"), "human or empty"),
        (("--owner", ""), "human or empty"),
        (("--ticket", "1", "--owner", "opus"), "--ticket"),
    ):
        with subtests.test(args=args):
            result = next_repo.run("run", *args, exit_code=1)
            assert message in result.stderr


def test_run_explicit_ticket_accepts_agent_owner_but_not_human(next_repo: NextRepo):
    """`run --ticket` works a ticket owned by an agent but refuses a human-owned one, so people's
    tickets stay with people.
    """
    config = next_repo.root / "chitty.toml"
    config.write_text(
        config.read_text()
        .replace(
            'agent_command = "pi --chitty-{mode} {id}"',
            'agent_command = "fake {mode} {id}"',
        )
        .replace("autocommit = false", 'autocommit = true\nsetup = "true"')
    )
    next_repo.git("init", "--quiet")
    next_repo.git("branch", "-M", "main")
    next_repo.git("config", "user.email", "test@example.com")
    next_repo.git("config", "user.name", "Test")
    opus = next_repo.add("Opus work", owner="opus")
    next_repo.git("add", "--all")
    next_repo.git("commit", "--quiet", "-m", "setup")

    fake = next_repo.root / "bin" / "fake"
    fake.parent.mkdir()
    fake.write_text(
        "#!" + sys.executable + "\n"
        "import subprocess, sys\n"
        "from pathlib import Path\n"
        "path = next(Path('chitty/tasks').glob(sys.argv[2] + '--*.md'))\n"
        "path.write_text(path.read_text().replace('status: doing', 'status: blocked'))\n"
        "subprocess.run(['git', 'add', str(path)], check=True)\n"
        "subprocess.run(['git', 'commit', '--quiet', '-m', 'agent'], "
        "check=True)\n"
    )
    fake.chmod(fake.stat().st_mode | stat.S_IXUSR)
    old_path = os.environ.get("PATH", "")
    os.environ["PATH"] = f"{fake.parent}:{old_path}"
    try:
        result = next_repo.run("run", "--ticket", opus)
    finally:
        os.environ["PATH"] = old_path
    assert result.stdout == f"{opus}: doing → blocked\n"

    human = next_repo.add("Human work", owner="human")
    result = next_repo.run("run", "--ticket", human, exit_code=1)
    assert "owner is human" in result.stderr


def test_run_mode_selects_only_its_own_tickets_and_is_not_forwarded(next_repo: NextRepo):
    """`run --mode` takes only that mode's tickets and is not passed to the agent, while arguments
    after `--` are.
    """
    config = next_repo.root / "chitty.toml"
    config.write_text(
        config.read_text()
        .replace('agent_command = "pi --chitty-{mode} {id}"', 'agent_command = "fake {mode} {id}"')
        .replace("autocommit = false", 'autocommit = true\nsetup = "true"')
    )
    next_repo.git("init", "--quiet")
    next_repo.git("branch", "-M", "main")
    next_repo.git("config", "user.email", "test@example.com")
    next_repo.git("config", "user.name", "Test")
    todo = next_repo.add("Todo")
    next_repo.git("add", "--all")
    next_repo.git("commit", "--quiet", "-m", "setup")
    fake = next_repo.root / "bin" / "fake"
    fake.parent.mkdir()
    fake.write_text(
        "#!" + sys.executable + "\n"
        "import subprocess, sys\n"
        "from pathlib import Path\n"
        "Path('invocation').write_text(' '.join(sys.argv[1:]))\n"
        "path = next(Path('chitty/tasks').glob(sys.argv[2] + '--*.md'))\n"
        "text = path.read_text()\n"
        "for status in ('doing', 'review'):\n"
        "    text = text.replace(f'status: {status}\\n', 'status: blocked\\n')\n"
        "path.write_text(text)\n"
        "subprocess.run(['git', 'commit', '--quiet', '-am', 'agent'], check=True)\n"
    )
    fake.chmod(fake.stat().st_mode | stat.S_IXUSR)
    old_path = os.environ.get("PATH", "")
    os.environ["PATH"] = f"{fake.parent}:{old_path}"
    try:
        idle = next_repo.run("run", "--mode", "review", exit_code=3)
        assert idle.stdout == ""
        assert idle.stderr.splitlines()[-1] == "no next ticket for --mode review"

        review = next_repo.add("Review", status="review")
        next_repo.git("add", "--all")
        next_repo.git("commit", "--quiet", "-m", "review")
        next_repo.git("branch", review.lower())
        worked = next_repo.run("run", "--mode", "work", "--", "--forwarded")
        assert worked.stdout == f"{todo}: doing → blocked\n"
        invocation = (next_repo.root / f".worktrees/{todo.lower()}/invocation").read_text()
        assert invocation == f"work {todo} --forwarded"

        next_repo.add("Another todo")  # `autocommit` commits it on `main`.
        reviewed = next_repo.run("run", "--mode", "review", "--", "--forwarded")
        assert reviewed.stdout == f"{review}: review → blocked\n"
        invocation = (next_repo.root / f".worktrees/{review.lower()}/invocation").read_text()
        assert invocation == f"review {review} --forwarded"

        idle = next_repo.run("run", "--mode", "review", exit_code=3)
        assert idle.stdout == ""
        assert idle.stderr.splitlines()[-1] == "no next ticket for --mode review"
    finally:
        os.environ["PATH"] = old_path


def test_run_repeated_modes_selects_available_work(next_repo: NextRepo):
    """`run` with both modes falls back to work when no review is waiting."""
    config = next_repo.root / "chitty.toml"
    config.write_text(
        config.read_text()
        .replace('agent_command = "pi --chitty-{mode} {id}"', 'agent_command = "fake {mode} {id}"')
        .replace("autocommit = false", 'autocommit = true\nsetup = "true"')
    )
    next_repo.git("init", "--quiet")
    next_repo.git("branch", "-M", "main")
    next_repo.git("config", "user.email", "test@example.com")
    next_repo.git("config", "user.name", "Test")
    todo = next_repo.add("Todo")
    next_repo.git("add", "--all")
    next_repo.git("commit", "--quiet", "-m", "setup")
    fake = next_repo.root / "bin" / "fake"
    fake.parent.mkdir()
    fake.write_text(
        "#!" + sys.executable + "\n"
        "import subprocess, sys\n"
        "from pathlib import Path\n"
        "path = next(Path('chitty/tasks').glob(sys.argv[2] + '--*.md'))\n"
        "path.write_text(path.read_text().replace('status: doing\\n', 'status: blocked\\n'))\n"
        "subprocess.run(['git', 'commit', '--quiet', '-am', 'agent'], check=True)\n"
    )
    fake.chmod(fake.stat().st_mode | stat.S_IXUSR)
    previous = os.environ.get("PATH", "")
    os.environ["PATH"] = f"{fake.parent}:{previous}"
    try:
        result = next_repo.run("run", "--mode", "review", "--mode", "work")
    finally:
        os.environ["PATH"] = previous
    assert result.stdout == f"{todo}: doing → blocked\n"


def test_run_loop_forwards_every_mode(next_repo: NextRepo):
    """`run --loop` passes every `--mode` to each child run, so the loop keeps its filters."""
    repo = Repo.open(next_repo.root)
    with (
        patch("chitty.run.Path.is_file", return_value=True),
        patch(
            "chitty.run.LoopSignals.attempt", return_value=subprocess.CompletedProcess([], 1)
        ) as run,
    ):
        assert run_loop(repo, ("--mode", "review", "--mode", "work")) == 1
    assert run.call_args.args[0][-4:] == ["--mode", "review", "--mode", "work"]


def test_run_overlaps_one_worker_and_one_reviewer(next_repo: NextRepo):
    """A worker can start a review run while it works, and each records its own actor, so one worker
    and one reviewer can overlap.
    """
    config = next_repo.root / "chitty.toml"
    config.write_text(
        config.read_text()
        .replace(
            'agent_command = "pi --chitty-{mode} {id}"',
            'agent_command = "fake-agent {mode} {id}"',
        )
        .replace("autocommit = false", 'autocommit = true\nsetup = "true"')
    )
    next_repo.git("init", "--quiet")
    exclude = next_repo.root / ".git" / "info" / "exclude"
    exclude.write_text(exclude.read_text() + "\n/bin/\n")
    next_repo.git("branch", "-M", "main")
    next_repo.git("config", "user.email", "test@example.com")
    next_repo.git("config", "user.name", "Test")
    worker_id = next_repo.add("Work")
    reviewer_id = next_repo.add("Review", status="review")
    next_repo.git("add", "--all")
    next_repo.git("commit", "--quiet", "-m", "setup")
    next_repo.git("branch", reviewer_id.lower())

    fake = next_repo.root / "bin" / "fake-agent"
    fake.parent.mkdir()
    chitty = str(Path(sys.executable).parent / "chitty")
    fake.write_text(
        "#!" + sys.executable + "\n"
        "import os, pathlib, subprocess, sys\n"
        "root = pathlib.Path.cwd()\n"
        "mode, ticket = sys.argv[1:3]\n"
        f"chitty = {chitty!r}\n"
        "if mode == 'work':\n"
        "    subprocess.run([chitty, 'run', '--mode', 'review'], check=True,\n"
        "                    stdout=subprocess.DEVNULL)\n"
        "    command = [chitty, 'edit', ticket, '--status', 'blocked',\n"
        "               '--note', 'worker finished']\n"
        "else:\n"
        "    command = [chitty, 'edit', ticket, '--status', 'done',\n"
        "               '--note', 'Reviewed: overlap test']\n"
        "subprocess.run(command, check=True, stdout=subprocess.DEVNULL)\n"
    )
    fake.chmod(fake.stat().st_mode | stat.S_IXUSR)
    next_repo.add_cleanup(
        next_repo.git,
        "worktree",
        "remove",
        "--force",
        str(next_repo.root / ".worktrees" / worker_id.lower()),
    )
    reviewer_worktree = next_repo.root / ".worktrees" / reviewer_id.lower()
    next_repo.add_cleanup(
        lambda: (
            next_repo.git("worktree", "remove", "--force", str(reviewer_worktree))
            if reviewer_worktree.exists()
            else None
        )
    )
    previous_path = os.environ.get("PATH", "")
    os.environ["PATH"] = f"{fake.parent}:{previous_path}"
    try:
        result = next_repo.run("run", "--mode", "work")
    finally:
        os.environ["PATH"] = previous_path

    assert result.stdout == f"{worker_id}: doing → blocked\n"
    worker = next_repo.root / ".worktrees" / worker_id.lower()
    assert worker.exists()
    worker_task = Repo.open(worker).find(Repo.open(worker).resolve(worker_id)).task
    review_task = (
        Repo.open(next_repo.root).find(Repo.open(next_repo.root).resolve(reviewer_id)).task
    )
    assert worker_task.frontmatter.status == "blocked"
    assert review_task.frontmatter.status == "done"
    worker_history = worker_task.section("History") or ""
    review_history = review_task.section("History") or ""
    worker_actors = {
        line.split()[2]
        for line in worker_history.splitlines()
        if "todo → doing" in line or "doing → blocked" in line
    }
    review_actors = {
        line.split()[2] for line in review_history.splitlines() if "review → done" in line
    }
    assert len(worker_actors) == 1
    assert len(review_actors) == 1
    assert worker_actors != review_actors


def test_run_refuses_mode_with_ticket_before_anything_else(next_repo: NextRepo):
    """`--mode` with `--ticket` fails before any other step, so the user sees the real conflict and
    no worktree is made.
    """
    # Outside Git, so any later step would fail with a different error.
    next_repo.add("Todo")
    result = next_repo.run("run", "--mode", "work", "--ticket", "1", exit_code=1)
    assert "--mode cannot be used with --ticket" in result.stderr
    assert list(next_repo.root.glob(".worktrees")) == []


def test_run_uses_committed_change_from_ticket_worktree(next_repo: NextRepo):
    """`chitty run` reuses an existing worktree on the ticket branch and reads the committed status
    there, so work is not duplicated.
    """
    config = next_repo.root / "chitty.toml"
    config.write_text(
        config.read_text().replace("autocommit = false", 'autocommit = true\nsetup = "true"')
    )
    next_repo.git("init", "--quiet")
    next_repo.git("branch", "-M", "main")
    next_repo.git("config", "user.email", "test@example.com")
    next_repo.git("config", "user.name", "Test")
    next_repo.add("Todo")
    next_repo.git("add", "--all")
    next_repo.git("commit", "--quiet", "-m", "setup")
    worker = next_repo.tmp / "ticket-worktree"
    next_repo.git("worktree", "add", "--quiet", "-b", "task-1", str(worker))
    next_repo.add_cleanup(next_repo.git, "worktree", "remove", "--force", str(worker))
    fake = next_repo.root / "bin" / "pi"
    fake.parent.mkdir()
    fake.write_text(
        "#!" + sys.executable + "\n"
        "import os, pathlib, subprocess, time\n"
        "assert pathlib.Path.cwd() == pathlib.Path(os.environ['WORKER'])\n"
        "path = pathlib.Path(os.environ['WORKER']) / 'chitty/tasks/TASK-1--todo.md'\n"
        "path.write_text(path.read_text().replace('status: doing', 'status: blocked'))\n"
        "time.sleep(1)\n"
        "subprocess.run(['git', 'add', str(path)], cwd=os.environ['WORKER'], check=True)\n"
        "subprocess.run(\n"
        "    ['git', 'commit', '--quiet', '-m', 'worker change'],\n"
        "    cwd=os.environ['WORKER'], check=True,\n"
        ")\n"
    )
    fake.chmod(fake.stat().st_mode | stat.S_IXUSR)
    old_path = os.environ.get("PATH", "")
    os.environ["PATH"] = f"{fake.parent}:{old_path}"
    os.environ["WORKER"] = str(worker)
    try:
        result = next_repo.run("run")
    finally:
        os.environ["PATH"] = old_path
        os.environ.pop("WORKER", None)
    assert result.stdout == "TASK-1: doing → blocked\n"
    assert next_repo.git("-C", str(worker), "branch", "--show-current").strip() == "task-1"
    assert "status: blocked" in (next_repo.root / "chitty/tasks/TASK-1--todo.md").read_text()
    assert "not landed TASK-1:" not in result.stderr
    assert "status: blocked" in next_repo.git("show", "task-1:chitty/tasks/TASK-1--todo.md")


def test_run_reports_success_when_agent_merges_and_removes_worktree(next_repo: NextRepo):
    """`chitty run` reports the new status when the agent landed its branch and removed the worktree
    itself, so cleanup is not a failure.
    """
    config = next_repo.root / "chitty.toml"
    config.write_text(
        config.read_text().replace("autocommit = false", 'autocommit = true\nsetup = "true"')
    )
    next_repo.git("init", "--quiet")
    exclude = next_repo.root / ".git" / "info" / "exclude"
    exclude.write_text(exclude.read_text() + "\n/bin/\n")
    next_repo.git("branch", "-M", "main")
    next_repo.git("config", "user.email", "test@example.com")
    next_repo.git("config", "user.name", "Test")
    next_repo.add("Todo")
    next_repo.git("add", "--all")
    next_repo.git("commit", "--quiet", "-m", "setup")
    worker = next_repo.root / ".worktrees" / "task-1"
    fake = next_repo.root / "bin" / "pi"
    fake.parent.mkdir()
    fake.write_text(
        "#!" + sys.executable + "\n"
        "import os, pathlib, subprocess\n"
        "worker = pathlib.Path.cwd()\n"
        "path = worker / 'chitty/tasks/TASK-1--todo.md'\n"
        "path.write_text(path.read_text().replace('status: doing', 'status: done'))\n"
        "subprocess.run(['git', 'add', str(path)], check=True)\n"
        "subprocess.run(['git', 'commit', '--quiet', '-m', 'finish'], check=True)\n"
        "main = pathlib.Path(os.environ['MAIN'])\n"
        "(main / 'main-change.txt').write_text('new main commit\\n')\n"
        "subprocess.run(['git', '-C', str(main), 'add', 'main-change.txt'], check=True)\n"
        "subprocess.run(['git', '-C', str(main), 'commit', '--quiet', "
        "'-m', 'move main'], check=True)\n"
    )
    fake.chmod(fake.stat().st_mode | stat.S_IXUSR)
    previous = os.environ.get("PATH", "")
    os.environ["PATH"] = f"{fake.parent}:{previous}"
    os.environ["MAIN"] = str(next_repo.root)
    try:
        result = next_repo.run("run")
    finally:
        os.environ["PATH"] = previous
        os.environ.pop("MAIN", None)
    assert result.stdout == "TASK-1: doing → done\n"
    assert not worker.exists()
    assert next_repo.git("branch", "--list", "task-1") == ""
    assert (next_repo.root / "main-change.txt").read_text() == "new main commit\n"


def test_run_reports_status_when_agent_removes_worktree_but_keeps_branch(next_repo: NextRepo):
    """`chitty run` reads the status from the branch when the agent removed only the worktree, for
    work and review alike.
    """
    config = next_repo.root / "chitty.toml"
    config.write_text(
        config.read_text().replace("autocommit = false", 'autocommit = true\nsetup = "true"')
    )
    next_repo.git("init", "--quiet")
    next_repo.git("branch", "-M", "main")
    next_repo.git("config", "user.email", "test@example.com")
    next_repo.git("config", "user.name", "Test")
    next_repo.add("Work")
    next_repo.git("add", "--all")
    next_repo.git("commit", "--quiet", "-m", "setup")
    fake = next_repo.root / "bin" / "pi"
    fake.parent.mkdir()
    fake.write_text(
        "#!" + sys.executable + "\n"
        "import os, pathlib, subprocess, sys\n"
        "worker = pathlib.Path.cwd()\n"
        "path = next((worker / 'chitty/tasks').glob(sys.argv[2] + '--*.md'))\n"
        "status = os.environ['TARGET_STATUS']\n"
        "text = path.read_text().replace('status: doing', f'status: {status}')\n"
        "text = text.replace('status: review', f'status: {status}')\n"
        "path.write_text(text)\n"
        "subprocess.run(['git', 'add', str(path)], check=True)\n"
        "subprocess.run(['git', 'commit', '--quiet', '-m', 'finish'], check=True)\n"
        "subprocess.run([\n"
        "    'git', '-C', os.environ['MAIN'], 'worktree', 'remove', '--force', str(worker)\n"
        "], check=True)\n"
    )
    fake.chmod(fake.stat().st_mode | stat.S_IXUSR)
    previous = os.environ.get("PATH", "")
    os.environ["PATH"] = f"{fake.parent}:{previous}"
    os.environ["MAIN"] = str(next_repo.root)
    os.environ["TARGET_STATUS"] = "blocked"
    try:
        result = next_repo.run("run")
    finally:
        os.environ["PATH"] = previous
        os.environ.pop("MAIN", None)
        os.environ.pop("TARGET_STATUS", None)
    assert result.stdout == "TASK-1: doing → blocked\n"

    next_repo.add("Review", status="review")
    next_repo.git("add", "--all")
    next_repo.git("commit", "--quiet", "-m", "review")
    next_repo.git("branch", "task-2")
    os.environ["PATH"] = f"{fake.parent}:{previous}"
    os.environ["MAIN"] = str(next_repo.root)
    os.environ["TARGET_STATUS"] = "done"
    try:
        result = next_repo.run("run")
    finally:
        os.environ["PATH"] = previous
        os.environ.pop("MAIN", None)
        os.environ.pop("TARGET_STATUS", None)
    assert result.stdout == "TASK-2: review → done\n"


def test_run_rejects_lost_ticket_when_worktree_and_branch_are_removed(next_repo: NextRepo):
    """`chitty run` fails, naming the ticket, when the agent removed both worktree and branch, so
    lost work is never reported as done.
    """
    config = next_repo.root / "chitty.toml"
    config.write_text(
        config.read_text().replace("autocommit = false", 'autocommit = true\nsetup = "true"')
    )
    next_repo.git("init", "--quiet")
    next_repo.git("branch", "-M", "main")
    next_repo.git("config", "user.email", "test@example.com")
    next_repo.git("config", "user.name", "Test")
    next_repo.add("Work")
    next_repo.git("add", "--all")
    next_repo.git("commit", "--quiet", "-m", "setup")
    fake = next_repo.root / "bin" / "pi"
    fake.parent.mkdir()
    fake.write_text(
        "#!" + sys.executable + "\n"
        "import os, pathlib, subprocess\n"
        "main = pathlib.Path(os.environ['MAIN'])\n"
        "worker = pathlib.Path.cwd()\n"
        "branch = subprocess.check_output(\n"
        "    ['git', 'branch', '--show-current'], text=True\n"
        ").strip()\n"
        "subprocess.run([\n"
        "    'git', '-C', str(main), 'worktree', 'remove', '--force', str(worker)\n"
        "], check=True)\n"
        "subprocess.run(['git', '-C', str(main), 'branch', '-D', branch], check=True)\n"
    )
    fake.chmod(fake.stat().st_mode | stat.S_IXUSR)
    previous = os.environ.get("PATH", "")
    os.environ["PATH"] = f"{fake.parent}:{previous}"
    os.environ["MAIN"] = str(next_repo.root)
    try:
        result = next_repo.run("run", exit_code=1)
    finally:
        os.environ["PATH"] = previous
        os.environ.pop("MAIN", None)
    assert "TASK-1" in result.stderr
    assert "worktree and branch were removed" in result.stderr

    next_repo.add("Review", status="review")
    next_repo.git("add", "--all")
    next_repo.git("commit", "--quiet", "-m", "review")
    next_repo.git("branch", "task-2")
    os.environ["PATH"] = f"{fake.parent}:{previous}"
    os.environ["MAIN"] = str(next_repo.root)
    try:
        result = next_repo.run("run", exit_code=1)
    finally:
        os.environ["PATH"] = previous
        os.environ.pop("MAIN", None)
    assert "TASK-2" in result.stderr
    assert "worktree and branch were removed" in result.stderr


def test_run_uses_runner_chitty_and_drops_usage_file(next_repo: NextRepo):
    """Agents get the runner's own `chitty` first on `PATH` and no inherited `CHITTY_USAGE_FILE`, so
    they use the same Chitty and log nothing to the parent.
    """
    config = next_repo.root / "chitty.toml"
    config.write_text(
        config.read_text()
        .replace(
            'agent_command = "pi --chitty-{mode} {id}"',
            'agent_command = "fake-agent {mode} {id}"',
        )
        .replace("autocommit = false", 'autocommit = true\nsetup = "true"')
    )
    next_repo.git("init", "--quiet")
    exclude = next_repo.root / ".git" / "info" / "exclude"
    exclude.write_text(exclude.read_text() + "\n/bin/\n")
    next_repo.git("branch", "-M", "main")
    next_repo.git("config", "user.email", "test@example.com")
    next_repo.git("config", "user.name", "Test")
    next_repo.add("Todo")
    next_repo.git("add", "--all")
    next_repo.git("commit", "--quiet", "-m", "setup")

    bin_dir = next_repo.root / "bin"
    bin_dir.mkdir()
    report = next_repo.tmp / "agent-environment.json"
    fake_chitty = bin_dir / "chitty"
    fake_chitty.write_text(
        "#!" + sys.executable + "\n"
        "import pathlib, sys\n"
        f"pathlib.Path({str(report)!r}).write_text('fake chitty')\n"
        "sys.exit(99)\n"
    )
    fake_chitty.chmod(fake_chitty.stat().st_mode | stat.S_IXUSR)
    agent = bin_dir / "fake-agent"
    runner_chitty = Path(sys.executable).parent / "chitty"
    agent.write_text(
        "#!" + sys.executable + "\n"
        "import json, os, pathlib, shutil, subprocess, sys\n"
        f"report = pathlib.Path({str(report)!r})\n"
        "report.write_text(json.dumps({\n"
        "    'chitty': os.path.realpath(shutil.which('chitty')),\n"
        "    'usage_file': os.environ.get('CHITTY_USAGE_FILE'),\n"
        "}))\n"
        "task = next(pathlib.Path('chitty/tasks').glob('TASK-1--*.md'))\n"
        "task.write_text(task.read_text().replace('status: doing', 'status: done'))\n"
        "subprocess.run(['git', 'add', str(task)], check=True)\n"
        "subprocess.run(['git', 'commit', '--quiet', '-m', 'agent'], "
        "check=True)\n"
    )
    agent.chmod(agent.stat().st_mode | stat.S_IXUSR)
    previous = {key: os.environ.get(key) for key in ("PATH", "CHITTY_USAGE_FILE")}
    os.environ["PATH"] = f"{bin_dir}:{os.environ.get('PATH', '')}"
    os.environ["CHITTY_USAGE_FILE"] = "/parent/usage.jsonl"
    try:
        result = next_repo.run("run")
    finally:
        for key, value in previous.items():
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value
    assert result.stdout == "TASK-1: doing → done\n"
    environment = json.loads(report.read_text())
    assert environment["chitty"] == str(runner_chitty.resolve())
    assert environment["usage_file"] is None


def test_run_agent_stdin_is_closed(next_repo: NextRepo):
    config = next_repo.root / "chitty.toml"
    config.write_text(
        config.read_text().replace("autocommit = false", 'autocommit = true\nsetup = "true"')
    )
    next_repo.git("init", "--quiet")
    next_repo.git("branch", "-M", "main")
    next_repo.git("config", "user.email", "test@example.com")
    next_repo.git("config", "user.name", "Test")
    next_repo.add("Todo")
    next_repo.git("add", "--all")
    next_repo.git("commit", "--quiet", "-m", "setup")
    fake = next_repo.root / "bin" / "pi"
    fake.parent.mkdir()
    marker = next_repo.tmp / "stdin"
    fake.write_text(
        "#!" + sys.executable + "\nimport os, pathlib\n"
        f"marker = pathlib.Path({str(marker)!r})\n"
        "marker.write_text(str(os.fstat(0).st_rdev == os.stat(os.devnull).st_rdev))\n"
    )
    fake.chmod(fake.stat().st_mode | stat.S_IXUSR)
    command = [str(Path(sys.executable).parent / "chitty"), "run", "--mode", "work"]
    environment = os.environ | {"PATH": f"{fake.parent}:{os.environ.get('PATH', '')}"}
    with subprocess.Popen(
        command,
        cwd=next_repo.root,
        env=environment,
        stdin=subprocess.PIPE,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    ) as process:
        assert process.wait(timeout=60) == 1
    assert marker.read_text() == "True"


def test_run_refreshes_setup_before_starting_pi(next_repo: NextRepo):
    """`chitty run` upgrades stale setup files and commits them before starting the agent, so agents
    always see current setup.
    """
    next_repo.add("Todo")
    config = next_repo.root / "chitty.toml"
    config.write_text(
        config.read_text().replace("autocommit = false", 'autocommit = true\nsetup = "true"')
    )
    next_repo.git("init", "--quiet")
    next_repo.git("branch", "-M", "main")
    next_repo.git("config", "user.email", "test@example.com")
    next_repo.git("config", "user.name", "Test")
    next_repo.git("add", "--all")
    next_repo.git("commit", "--quiet", "-m", "base")
    config = next_repo.root / "chitty.toml"
    config.write_text(config.read_text().replace(CHITTY_VERSION, "0.0.0"))
    next_repo.git("add", "chitty.toml")
    next_repo.git("commit", "--quiet", "-m", "stale setup")
    fake = next_repo.root / "bin" / "pi"
    fake.parent.mkdir()
    seen = next_repo.tmp / "seen-version"
    fake.write_text(
        "#!" + sys.executable + "\n"
        "import os, pathlib, tomllib\n"
        "config = tomllib.loads(pathlib.Path('chitty.toml').read_text())\n"
        "pathlib.Path(os.environ['SEEN']).write_text(config['chitty_version'])\n"
    )
    fake.chmod(fake.stat().st_mode | stat.S_IXUSR)
    old_path = os.environ.get("PATH", "")
    os.environ.update(PATH=f"{fake.parent}:{old_path}", SEEN=str(seen))
    try:
        result = next_repo.run("run", exit_code=1)
    finally:
        os.environ["PATH"] = old_path
        os.environ.pop("SEEN", None)

    assert seen.read_text() == CHITTY_VERSION
    assert str(config) in result.stderr
    assert "re-run `chitty init`" not in result.stderr
    assert "chitty: upgrade repository setup" in next_repo.git("log", "-3", "--format=%s")
    changed = next_repo.git("show", "--format=", "--name-only", "HEAD").splitlines()
    assert set(changed) <= {
        "chitty.toml",
        "AGENTS.md",
        ".gitignore",
        "CLAUDE.md",
        "chitty/tasks/TASK-1--todo.md",
    }


def test_run_stops_before_pi_when_refresh_fails_or_setup_is_dirty(next_repo: NextRepo):
    """`chitty run` stops before the agent when setup needs a newer Chitty or a setup file has local
    edits, so edits are never overwritten.
    """
    next_repo.add("Todo")
    config = next_repo.root / "chitty.toml"
    config.write_text(
        config.read_text().replace("autocommit = false", 'autocommit = true\nsetup = "true"')
    )
    next_repo.git("init", "--quiet")
    next_repo.git("branch", "-M", "main")
    next_repo.git("config", "user.email", "test@example.com")
    next_repo.git("config", "user.name", "Test")
    next_repo.git("add", "chitty.toml")
    next_repo.git("commit", "--quiet", "-m", "configure")
    next_repo.run("init")
    (next_repo.root / "AGENTS.md").write_text("# Agents\n")
    next_repo.git("add", "--all")
    next_repo.git("commit", "--quiet", "-m", "base")
    marker = next_repo.tmp / "pi-started"
    fake = next_repo.root / "bin" / "pi"
    fake.parent.mkdir()
    fake.write_text(
        "#!" + sys.executable + "\nimport os, pathlib\npathlib.Path(os.environ['MARKER']).touch()\n"
    )
    fake.chmod(fake.stat().st_mode | stat.S_IXUSR)
    old_path = os.environ.get("PATH", "")
    os.environ.update(PATH=f"{fake.parent}:{old_path}", MARKER=str(marker))
    try:
        config = next_repo.root / "chitty.toml"
        config.write_text(config.read_text().replace(CHITTY_VERSION, "99.0.0"))
        next_repo.git("add", "chitty.toml")
        next_repo.git("commit", "--quiet", "-m", "newer setup")
        newer = next_repo.run("run", exit_code=1)
        assert "needs Chitty 99.0.0 or later" in newer.stderr
        assert not marker.exists()
        config.write_text(config.read_text().replace("99.0.0", CHITTY_VERSION))
        next_repo.git("add", "chitty.toml")
        next_repo.git("commit", "--quiet", "-m", "current setup")
        agents = next_repo.root / "AGENTS.md"
        agents.write_text(agents.read_text() + "local edit\n")
        dirty = next_repo.run("run", exit_code=1)
        assert "AGENTS.md" in dirty.stderr
        assert not marker.exists()
        assert "local edit" in agents.read_text()
        assert " M AGENTS.md" in next_repo.git("status", "--short")
    finally:
        os.environ["PATH"] = old_path
        os.environ.pop("MARKER", None)


def test_run_refresh_is_silent_when_current_or_in_a_worktree(next_repo: NextRepo):
    """Setup refresh does nothing and says nothing when setup is current or the run starts in a
    linked worktree.
    """
    next_repo.add("Todo")
    config = next_repo.root / "chitty.toml"
    config.write_text(
        config.read_text().replace("autocommit = false", 'autocommit = true\nsetup = "true"')
    )
    next_repo.git("init", "--quiet")
    next_repo.git("branch", "-M", "main")
    next_repo.git("config", "user.email", "test@example.com")
    next_repo.git("config", "user.name", "Test")
    next_repo.git("add", "chitty.toml")
    next_repo.git("commit", "--quiet", "-m", "configure")
    next_repo.run("init")
    next_repo.git("add", "--all")
    next_repo.git("commit", "--allow-empty", "--quiet", "-m", "base")
    fake = next_repo.root / "bin" / "pi"
    fake.parent.mkdir()
    fake.write_text("#!" + sys.executable + "\n")
    fake.chmod(fake.stat().st_mode | stat.S_IXUSR)
    old_path = os.environ.get("PATH", "")
    os.environ["PATH"] = f"{fake.parent}:{old_path}"
    try:
        before = next_repo.git("rev-parse", "HEAD")
        current = next_repo.run("run", exit_code=1)
        assert next_repo.git("rev-parse", "HEAD") == before
        assert "setup" not in current.stderr
        worktree = next_repo.tmp / "worktree"
        next_repo.git("worktree", "add", "--quiet", "-b", "worker", str(worktree))
        next_repo.add_cleanup(next_repo.git, "worktree", "remove", "--force", str(worktree))
        previous = Path.cwd()
        os.chdir(worktree)
        try:
            linked = next_repo.run("run", exit_code=1)
        finally:
            os.chdir(previous)
        assert next_repo.git("rev-parse", "HEAD") == before
        assert "setup" not in linked.stderr
    finally:
        os.environ["PATH"] = old_path


def test_run_reports_all_missing_preflight_settings_together(next_repo: NextRepo):
    """`chitty run` lists every missing setting in one message before making a worktree, so a new
    user fixes the config in one pass.
    """
    config = next_repo.root / "chitty.toml"
    config.write_text(
        config.read_text()
        .replace("autocommit = false", "autocommit = true")
        .replace('check = "true"\n', "")
        .replace('agent_command = "pi --chitty-{mode} {id}"\n', "")
    )
    next_repo.git("init", "--quiet")
    next_repo.git("branch", "-M", "main")
    next_repo.git("config", "user.email", "test@example.com")
    next_repo.git("config", "user.name", "Test")
    next_repo.add("Todo")
    next_repo.git("add", "--all")
    next_repo.git("commit", "--quiet", "-m", "setup")

    result = next_repo.run("run", exit_code=1)

    assert "`chitty run` configuration is incomplete in chitty.toml" in result.stderr
    assert 'setup = "make install"' in result.stderr
    assert 'check = "make check"' in result.stderr
    assert "agent_command = " in result.stderr
    assert "requires `setup`" in result.stderr
    assert "requires `check`" in result.stderr
    assert not (next_repo.root / ".worktrees").exists()


def test_run_refuses_preflight_without_mutating(next_repo: NextRepo, subtests: pytest.Subtests):
    """Each bad run setting, or being off `main`, stops `chitty run` before any worktree or claim,
    so bad config never strands a ticket.
    """
    config = next_repo.root / "chitty.toml"
    config.write_text(
        config.read_text().replace("autocommit = false", 'autocommit = true\nsetup = "true"')
    )
    next_repo.git("init", "--quiet")
    next_repo.git("branch", "-M", "main")
    next_repo.git("config", "user.email", "test@example.com")
    next_repo.git("config", "user.name", "Test")
    next_repo.add("Todo")
    cases = (
        (
            "autocommit",
            lambda text: text.replace("autocommit = true", "autocommit = false"),
            None,
        ),
        ("setup", lambda text: text.replace('setup = "true"\n', ""), None),
        ("check", lambda text: text.replace('check = "true"\n', ""), None),
        (
            "unset",
            lambda text: text.replace('agent_command = "pi --chitty-{mode} {id}"\n', ""),
            None,
        ),
        (
            "blank",
            lambda text: text.replace(
                'agent_command = "pi --chitty-{mode} {id}"', 'agent_command = " "'
            ),
            None,
        ),
        (
            "quotes",
            lambda text: text.replace(
                'agent_command = "pi --chitty-{mode} {id}"',
                'agent_command = "pi \' --chitty-{mode} {id}"',
            ),
            None,
        ),
        ("mode", lambda text: text.replace("{mode}", "work"), None),
        ("id", lambda text: text.replace("{id}", "TASK-1"), None),
        ("relative", lambda text: text.replace("pi --chitty", "bin/pi --chitty"), None),
        ("missing", lambda text: text.replace("pi --chitty", "missing-agent --chitty"), None),
        ("branch", lambda text: text, None),
    )
    next_repo.git("add", "--all")
    next_repo.git("commit", "--quiet", "-m", "setup")
    original = config.read_text()
    for name, change, path in cases:
        with subtests.test(name):
            config.write_text(change(original))
            if name != "branch":
                next_repo.git("add", "chitty.toml")
                next_repo.git("commit", "--quiet", "-m", f"invalid {name} agent command")
            if name == "branch":
                next_repo.git("branch", "-M", "wrong")
            previous = os.environ.get("PATH")
            if path is not None:
                os.environ["PATH"] = path
            try:
                result = next_repo.run("run", exit_code=1)
            finally:
                if path is not None:
                    if previous is None:
                        os.environ.pop("PATH")
                    else:
                        os.environ["PATH"] = previous
                if name == "branch":
                    next_repo.git("branch", "-M", "main")
            expected = {
                "autocommit": (
                    "`chitty run` requires `autocommit = true` in chitty.toml, "
                    "so ticket changes reach every branch; `chitty init --autocommit` sets it"
                ),
                "setup": (
                    "`chitty run` requires `setup` in chitty.toml: the command that installs "
                    "a new ticket worktree's environment before the agent starts, for example "
                    'setup = "make install"'
                ),
                "check": "requires `check` in chitty.toml",
                "unset": "agent_command",
                "blank": "agent_command",
                "quotes": "agent_command",
                "mode": "agent_command",
                "id": "agent_command",
                "relative": "agent_command",
                "missing": "agent_command",
                "branch": "must be on branch main",
            }[name]
            assert expected in result.stderr
            assert not (next_repo.root / ".worktrees").exists()
            assert (
                Repo.open(next_repo.root)
                .find(Repo.open(next_repo.root).resolve("TASK-1"))
                .task.frontmatter.status
                == "todo"
            )
            config.write_text(original)


def test_run_preflight_message_names_pyproject_config(next_repo: NextRepo):
    """Preflight errors name `pyproject.toml` when the config lives there, so users edit the right
    file.
    """
    config = next_repo.root / "chitty.toml"
    pyproject = next_repo.root / "pyproject.toml"
    config_text = config.read_text().replace(
        "autocommit = false", 'autocommit = true\nsetup = "true"'
    )
    config.unlink()
    pyproject.write_text(
        "[tool.chitty]\n" + config_text.replace("[contexts.", "[tool.chitty.contexts.")
    )
    next_repo.git("init", "--quiet")
    next_repo.git("branch", "-M", "main")
    next_repo.git("config", "user.email", "test@example.com")
    next_repo.git("config", "user.name", "Test")
    next_repo.add("Todo")
    next_repo.git("add", "--all")
    next_repo.git("commit", "--quiet", "-m", "setup")
    pyproject.write_text(pyproject.read_text().replace('setup = "true"\n', ""))
    next_repo.git("add", "pyproject.toml")
    next_repo.git("commit", "--quiet", "-m", "remove setup")

    result = next_repo.run("run", exit_code=1)

    assert (
        "`chitty run` requires `setup` in pyproject.toml: the command that installs "
        "a new ticket worktree's environment before the agent starts, for example "
        'setup = "make install"' in result.stderr
    )


def test_run_setup_failure_does_not_start_pi_or_claim_ticket(next_repo: NextRepo):
    """A failing `setup` marks the ticket `error` in its worktree and never starts the agent, so
    agents do not work in a broken environment.
    """
    config = next_repo.root / "chitty.toml"
    config.write_text(
        config.read_text().replace("autocommit = false", 'autocommit = true\nsetup = "false"')
    )
    next_repo.git("init", "--quiet")
    next_repo.git("branch", "-M", "main")
    next_repo.git("config", "user.email", "test@example.com")
    next_repo.git("config", "user.name", "Test")
    next_repo.add("Todo")
    next_repo.git("add", "chitty.toml")
    next_repo.git("commit", "--quiet", "-m", "configure setup")
    marker = next_repo.root / "started"
    fake = next_repo.root / "bin" / "pi"
    fake.parent.mkdir()
    fake.write_text(
        "#!" + sys.executable + "\nfrom pathlib import Path\nPath('started').write_text('yes')\n"
    )
    fake.chmod(fake.stat().st_mode | stat.S_IXUSR)
    previous = os.environ.get("PATH", "")
    os.environ["PATH"] = f"{fake.parent}:{previous}"
    try:
        result = next_repo.run("run")
    finally:
        os.environ["PATH"] = previous
    assert "todo → error" in result.stdout
    assert not marker.exists()
    worktree = next_repo.root / ".worktrees" / "task-1"
    assert worktree.is_dir()
    assert (
        Repo.open(worktree).find(Repo.open(worktree).resolve("TASK-1")).task.frontmatter.status
        == "error"
    )


def test_run_check_failure_on_todo_ticket_files_fix(next_repo: NextRepo):
    """When `main` fails the check, `run` leaves a `todo` ticket unclaimed, records why on its
    branch and saves the log, so agents never start on a broken base.
    """
    config = next_repo.root / "chitty.toml"
    reporter = next_repo.root / "reporter.py"
    reports = next_repo.tmp / "reports"
    reporter.write_text(
        f"from pathlib import Path\np = Path({str(reports)!r})\n"
        "with p.open('a') as f: f.write('reported\\n')\n"
    )
    checker = next_repo.root / "check.py"
    checker.write_text(
        "from pathlib import Path\n"
        "import sys\n"
        "ticket = next(Path('chitty/tasks').glob('*.md'))\n"
        "Path('check-args').write_text(repr(sys.argv[1:]) + '\\n' + ticket.read_text())\n"
        "for number in range(1, 41): print(f'check line {number}')\n"
        "raise SystemExit(1)\n"
    )
    config.write_text(
        config.read_text()
        .replace('check = "true"', f"check = \"{sys.executable} {checker} 'quoted argument'\"")
        .replace(
            "autocommit = false",
            f'autocommit = true\nsetup = "true"\nerror_reporter = "{sys.executable} {reporter}"',
        )
    )
    next_repo.git("init", "--quiet")
    next_repo.git("branch", "-M", "main")
    next_repo.git("config", "user.email", "test@example.com")
    next_repo.git("config", "user.name", "Test")
    next_repo.add("Todo")
    next_repo.git("add", "--all")
    next_repo.git("commit", "--quiet", "-m", "configure")
    next_repo.run("init")
    next_repo.git("add", "--all")
    next_repo.git("commit", "--allow-empty", "--quiet", "-m", "setup")

    next_repo.install_fake_pi("from pathlib import Path\nPath('started').write_text('yes')\n")
    result = next_repo.run("run", exit_code=0)

    assert result.stderr.count("main fails the check") == 1
    checked = (next_repo.root / ".worktrees/task-1/check-args").read_text()
    assert "['quoted argument']" in checked
    assert "status: doing" in checked
    assert "running check in" in result.stderr
    assert not (next_repo.root / ".worktrees/task-1/started").exists()
    repo = Repo.open(next_repo.root)
    task = repo.find(repo.resolve("TASK-1")).task
    assert task.frontmatter.status == "todo"
    fix = repo.find(repo.resolve("TASK-2")).task
    assert reports.read_text() == "reported\n"
    description = fix.render()
    assert str(checker) in description
    assert "check exited with status 1" in description
    assert "check line 12" in description and "check line 11\n" not in description
    assert ".git/chitty/run/TASK-1-" in description
    assert "lowering thresholds" in description
    assert "TASK-2" in result.stderr
    assert set(fix.frontmatter.labels) == {"bug", "main-check-failed"}
    assert fix.frontmatter.priority == "high"
    assert str(next_action(repo).id) == "TASK-2"
    worktree = next_repo.root / ".worktrees/task-1"
    detail = next_repo.assert_saved_main_check(result, worktree)
    ticket_path = next((worktree / "chitty/tasks").glob("TASK-1--*.md"))
    relative_ticket_path = str(ticket_path.relative_to(worktree))
    main_ticket = next_repo.git("show", f"main:{relative_ticket_path}")
    assert "status: todo" in main_ticket
    branch_commits = next_repo.git("rev-list", "--reverse", "main..task-1").splitlines()
    assert "status: doing" in next_repo.git("show", f"{branch_commits[0]}:{relative_ticket_path}")
    branch_ticket = next_repo.git("show", f"task-1:{relative_ticket_path}")
    assert "status: todo" in branch_ticket
    assert "Runner error (check)" not in branch_ticket
    assert detail in branch_ticket
    assert str(next((next_repo.root / ".git/chitty/run").glob("TASK-1-*.log"))) in branch_ticket
    assert "Not started: `main` fails the check" in branch_ticket
    assert "check line" not in branch_ticket
    log_path = worktree / ".chitty/check.log"
    log = log_path.read_text()
    assert len(log.splitlines()) == 42
    assert "check line 11\n" not in result.stderr
    assert log.startswith("# chitty check: ")
    assert "check line 6\n" in log
    assert log.endswith("# exit 1\n")
    status = next_repo.git("-C", str(worktree), "status", "--short", "--untracked-files=all")
    assert status == "?? check-args\n"
    next_repo.git("-C", str(worktree), "check-ignore", "-q", ".chitty/check.log")
    log_path.write_text("old\n")
    from chitty.commands import run_logged

    command = tomllib.loads((next_repo.root / "chitty.toml").read_text())["check"]
    assert run_logged("check", command, worktree, 0) == 1
    assert not log_path.read_text().startswith("old\n")
    assert "check line 6\n" in log_path.read_text()
    assert next_repo.git("rev-list", "--count", "main..task-1").strip() == "2"
    changed_paths = next_repo.git("show", "--pretty=format:", "--name-only", "task-1").splitlines()
    assert changed_paths == [relative_ticket_path]


def test_file_main_check_failure_reuses_open_ticket(next_repo: NextRepo):
    from chitty.run import _file_main_check_failure

    next_repo.check_project("false")
    next_repo.commit_ticket("Todo", "todo")
    repo = Repo.open(next_repo.root)
    first = _file_main_check_failure(repo, "false", "first failure")
    second = _file_main_check_failure(repo, "false", "second failure")
    assert first == second
    tasks = Repo.open(next_repo.root).all_tasks()
    assert len([t for t in tasks if "main-check-failed" in t.task.frontmatter.labels]) == 1
    assert "second failure" in Repo.open(next_repo.root).find(first).task.render()


def test_loop_starts_main_check_fix(next_repo: NextRepo):
    next_repo.write_failing_checker()
    next_repo.commit_ticket("Todo", "todo")
    marker = next_repo.tmp / "agent-started"
    next_repo.install_fake_pi(
        f"from pathlib import Path\nPath({str(marker)!r}).write_text(str(Path.cwd()))\n"
    )
    with patch("chitty.run.time.sleep"):
        next_repo.run("run", "--loop", exit_code=1)
    assert marker.read_text().endswith("task-2")


def test_run_check_failure_on_main_check_fix_starts_agent(next_repo: NextRepo):
    next_repo.write_failing_checker()
    next_repo.add("Fix main", labels=["main-check-failed"])
    next_repo.git("add", "--all")
    next_repo.git("commit", "--quiet", "-m", "setup")
    seen = next_repo.root / "seen"
    next_repo.install_fake_pi(
        "from pathlib import Path\n"
        "import subprocess\n"
        f"seen = Path({str(seen)!r})\n"
        "path = next(Path('chitty/tasks').glob('*.md'))\n"
        "seen.write_text(path.read_text())\n"
        "path.write_text(path.read_text().replace('status: doing', 'status: review'))\n"
        "subprocess.run(['git', 'add', str(path)], check=True)\n"
        "subprocess.run(['git', 'commit', '--quiet', '-m', 'review'], check=True)\n"
    )
    result = next_repo.run("run")
    assert result.stdout == "TASK-1: doing → review\n", result.stderr
    assert "Check failed before this session" in seen.read_text()
    repo = Repo.open(next_repo.root / ".worktrees/task-1")
    assert repo.find(repo.resolve("TASK-1")).task.frontmatter.status == "review"


def test_run_names_title_when_checking(next_repo: NextRepo):
    next_repo.write_failing_checker()
    title = "Fix the parser without shortening this title"
    next_repo.commit_ticket(title, "todo")
    next_repo.install_fake_pi("pass\n")

    result = next_repo.run("run")

    assert "TASK-2" in result.stderr
    assert f"TASK-1 ({title}): running check in" in result.stderr


def test_run_check_failure_on_todo_ticket_with_uncommitted_work_starts_agent(next_repo: NextRepo):
    """A failing check on uncommitted work starts the agent with the affected paths."""
    next_repo.write_failing_checker()
    next_repo.commit_ticket("Todo", "todo")
    next_repo.git("worktree", "add", "-b", "task-1", ".worktrees/task-1", "main")
    (next_repo.root / ".worktrees/task-1/left.py").write_text("unfinished = True\n")
    seen = next_repo.root / "seen"
    next_repo.install_fake_pi(
        "from pathlib import Path\n"
        "import subprocess\n"
        f"seen = Path({str(seen)!r})\n"
        "path = next(Path('chitty/tasks').glob('*.md'))\n"
        "seen.write_text(path.read_text())\n"
        "path.write_text(path.read_text().replace('status: doing', 'status: review'))\n"
        "subprocess.run(['git', 'add', str(path), 'left.py'], check=True)\n"
        "subprocess.run(['git', 'commit', '--quiet', '-m', 'review'], check=True)\n"
    )

    result = next_repo.run("run")

    assert result.stdout == "TASK-1: doing → review\n", result.stderr
    assert "Check failed before this session" in seen.read_text()
    assert "`left.py`" in seen.read_text()
    repo = Repo.open(next_repo.root / ".worktrees/task-1")
    assert repo.find(repo.resolve("TASK-1")).task.frontmatter.status == "review"


def test_run_check_failure_records_markdown_like_output(next_repo: NextRepo):
    """Markdown-like output cannot corrupt either the original or fix ticket."""
    config = next_repo.root / "chitty.toml"
    checker = next_repo.root / "check.py"
    checker.write_text(
        "import sys\n"
        "print('FAIL: test_something')\n"
        "print('-' * 70)\n"
        "print('```')\n"
        "print('# not a heading')\n"
        "sys.stdout.write('tail without newline')\n"
        "raise SystemExit(1)\n"
    )
    config.write_text(
        config.read_text()
        .replace('check = "true"', f'check = "{sys.executable} {checker}"')
        .replace("autocommit = false", 'autocommit = true\nsetup = "true"')
    )
    next_repo.git("init", "--quiet")
    next_repo.git("branch", "-M", "main")
    next_repo.git("config", "user.email", "test@example.com")
    next_repo.git("config", "user.name", "Test")
    next_repo.add("Todo")
    next_repo.git("add", "--all")
    next_repo.git("commit", "--quiet", "-m", "setup")

    next_repo.install_fake_pi("from pathlib import Path\nPath('started').write_text('yes')\n")
    next_repo.run("run")
    fix = Repo.open(next_repo.root).find(TaskId.parse("TASK-2")).task
    assert "# not a heading" in fix.render()

    repo = Repo.open(next_repo.root / ".worktrees/task-1")
    task = repo.find(repo.resolve("TASK-1")).task
    assert task.frontmatter.status == "todo"
    notes = task.section("Notes") or ""
    assert "FAIL: test_something" not in notes
    assert "# not a heading" not in notes
    log = (next_repo.root / ".worktrees/task-1/.chitty/check.log").read_text()
    assert "FAIL: test_something\n" in log
    assert "```\n" in log
    assert "# not a heading\n" in log
    assert log.endswith("tail without newline\n# exit 1\n")


def test_run_check_failure_on_todo_ticket_with_work_starts_agent(next_repo: NextRepo):
    """A failing check on a `todo` ticket whose branch has work starts the agent with a note, since
    the failure may be its own unfinished work.
    """
    next_repo.write_failing_checker()
    next_repo.commit_ticket("Todo", "todo")
    next_repo.git("switch", "-c", "task-1")
    (next_repo.root / "work.py").write_text("unfinished = True\n")
    next_repo.git("add", "work.py")
    next_repo.git("commit", "--quiet", "-m", "unfinished work")
    next_repo.git("switch", "main")
    seen = next_repo.root / "seen"
    next_repo.install_fake_pi(
        "from pathlib import Path\n"
        "import subprocess\n"
        f"seen = Path({str(seen)!r})\n"
        "path = next(Path('chitty/tasks').glob('*.md'))\n"
        "seen.write_text(path.read_text())\n"
        "path.write_text(path.read_text().replace('status: doing', 'status: review'))\n"
        "subprocess.run(['git', 'add', str(path)], check=True)\n"
        "subprocess.run(['git', 'commit', '--quiet', '-m', 'review'], check=True)\n"
    )
    result = next_repo.run("run")
    assert result.stdout == "TASK-1: doing → review\n", result.stderr
    assert "Check failed before this session" in seen.read_text()


def test_run_check_failure_on_todo_ticket_with_only_ticket_commits_files_fix(next_repo: NextRepo):
    """Ticket-only commits do not count as work, so a failing check files a fix."""
    next_repo.write_failing_checker()
    next_repo.commit_ticket("Todo", "todo")
    next_repo.run("init")
    next_repo.git("add", "--all")
    next_repo.git("commit", "--allow-empty", "--quiet", "-m", "initialize")
    next_repo.git("switch", "-c", "task-1")
    ticket = next((next_repo.root / "chitty/tasks").glob("TASK-1--*.md"))
    ticket.write_text(
        ticket.read_text().replace("## History", "## Notes\n\nPrior planning.\n\n## History")
    )
    next_repo.git("add", str(ticket))
    next_repo.git("commit", "--quiet", "-m", "planning")
    next_repo.git("switch", "main")
    marker = next_repo.tmp / "agent-started"
    next_repo.install_fake_pi(
        f"from pathlib import Path\nPath({str(marker)!r}).write_text('yes')\n"
    )
    result = next_repo.run("run")
    assert "TASK-2" in result.stderr
    assert result.stderr.count("main fails the check") == 1, result.stderr
    detail = next_repo.assert_saved_main_check(result, next_repo.root / ".worktrees/task-1")
    assert not marker.exists()
    repo = Repo.open(next_repo.root)
    assert repo.find(repo.resolve("TASK-1")).task.frontmatter.status == "todo"
    assert str(next_action(repo).id) == "TASK-2"
    branch_ticket = next_repo.git("show", f"task-1:{ticket.relative_to(next_repo.root)}")
    assert "status: todo" in branch_ticket
    assert "Not started: `main` fails the check" in branch_ticket
    assert detail in branch_ticket
    assert str(next((next_repo.root / ".git/chitty/run").glob("TASK-1-*.log"))) in branch_ticket
    assert "check line" not in branch_ticket
    assert "Runner error (check)" not in branch_ticket


def test_passing_check_writes_the_log_and_ignores_it_once(next_repo: NextRepo):
    """A passing check still writes its log and ignores `.chitty/` exactly once, so logs never show
    as changes and `info/exclude` does not grow.
    """
    next_repo.check_project("true")
    next_repo.commit_ticket("Doing", "doing")
    next_repo.git("branch", "task-1")
    next_repo.install_fake_pi(
        "from pathlib import Path\n"
        "import subprocess\n"
        "path = next(Path('chitty/tasks').glob('*.md'))\n"
        "path.write_text(path.read_text().replace('status: doing', 'status: review'))\n"
        "subprocess.run(['git', 'add', str(path)], check=True)\n"
        "subprocess.run(['git', 'commit', '--quiet', '-m', 'review'], check=True)\n"
    )
    result = next_repo.run("run")
    assert result.stdout == "TASK-1: doing → review\n", result.stderr
    worktree = next_repo.root / ".worktrees/task-1"
    log = worktree / ".chitty/check.log"
    assert log.read_text() == "# chitty check: true\n# exit 0\n"
    exclude_path = Path(
        next_repo.git("-C", str(worktree), "rev-parse", "--git-path", "info/exclude").strip()
    )
    if not exclude_path.is_absolute():
        exclude_path = worktree / exclude_path
    assert exclude_path.read_text().splitlines().count("/.chitty/") == 1
    from chitty.commands import ignore_run_log

    ignore_run_log(worktree)
    assert exclude_path.read_text().splitlines().count("/.chitty/") == 1


def test_run_logged_keeps_output_ending_in_a_multibyte_character(next_repo: NextRepo):
    """`run_logged` keeps a final multibyte character in the log, so non-ASCII check output is
    logged whole.
    """
    from chitty.commands import run_logged

    worktree = next_repo.root / "plain"
    worktree.mkdir()
    next_repo.git("-C", str(worktree), "init", "--quiet")
    assert run_logged("check", "printf é", worktree, 0) == 0
    log = (worktree / ".chitty/check.log").read_text(encoding="utf-8")
    assert log == "# chitty check: printf é\né\n# exit 0\n"


def test_run_check_failure_on_doing_ticket_starts_agent(next_repo: NextRepo):
    """A failing check on a `doing` ticket starts the agent with a short note pointing at the log,
    not the full output.
    """
    next_repo.write_failing_checker()
    next_repo.commit_ticket("Doing", "doing")
    next_repo.git("branch", "task-1")
    seen = next_repo.root / "seen"
    next_repo.install_fake_pi(
        "from pathlib import Path\n"
        "import subprocess\n"
        f"seen = Path({str(seen)!r})\n"
        "path = next(Path('chitty/tasks').glob('*.md'))\n"
        "seen.write_text(path.read_text())\n"
        "path.write_text(path.read_text().replace('status: doing', 'status: review'))\n"
        "subprocess.run(['git', 'add', str(path)], check=True)\n"
        "subprocess.run(['git', 'commit', '--quiet', '-m', 'review'], check=True)\n"
    )
    result = next_repo.run("run")

    assert result.stdout == "TASK-1: doing → review\n", result.stderr
    recorded = seen.read_text()
    assert "status: doing" in recorded
    assert "Check failed before this session" in recorded
    assert "check exited with status 1; output in `.chitty/check.log`" in recorded
    assert "check line" not in recorded
    log = (next_repo.root / ".worktrees/task-1/.chitty/check.log").read_text()
    for number in range(1, 26):
        assert f"check line {number}\n" in log
    assert next_repo.json("show", "TASK-1")["status"] == "review"


def test_run_check_failure_on_error_ticket_starts_repair_agent(next_repo: NextRepo):
    """With `--errors`, a failing check on an `error` ticket starts a repair agent with the same
    short note pointing at the log.
    """
    next_repo.write_failing_checker()
    next_repo.commit_ticket("Broken", "error")
    seen = next_repo.root / "seen"
    next_repo.install_fake_pi(
        "from pathlib import Path\n"
        "import subprocess\n"
        f"seen = Path({str(seen)!r})\n"
        "path = next(Path('chitty/tasks').glob('*.md'))\n"
        "seen.write_text(path.read_text())\n"
        "path.write_text(path.read_text().replace('status: error', 'status: review'))\n"
        "subprocess.run(['git', 'add', str(path)], check=True)\n"
        "subprocess.run(['git', 'commit', '--quiet', '-m', 'repair'], check=True)\n"
        "Path('repair.py').write_text('fixed = True\\n')\n"
        "subprocess.run(['git', 'add', 'repair.py'], check=True)\n"
        "subprocess.run(['git', 'commit', '--quiet', '-m', 'Task: TASK-1'], check=True)\n"
    )
    result = next_repo.run("run", "--errors")

    assert result.stdout == "TASK-1: error → review\n", result.stderr
    recorded = seen.read_text()
    assert "status: error" in recorded
    assert "Check failed before this session" in recorded
    assert "check exited with status 1; output in `.chitty/check.log`" in recorded
    assert "check line" not in recorded
    log = (next_repo.root / ".worktrees/task-1/.chitty/check.log").read_text()
    for number in range(1, 26):
        assert f"check line {number}\n" in log
    assert next_repo.json("show", "TASK-1")["status"] == "review"


def test_run_check_command_not_found_on_doing_ticket_errors_without_agent(next_repo: NextRepo):
    """A check command that is not found marks the ticket `error` without starting the agent, since
    no agent can fix that.
    """
    next_repo.check_project("no-such-chitty-check-command")
    next_repo.commit_ticket("Doing", "doing")
    next_repo.git("branch", "task-1")
    next_repo.install_fake_pi("from pathlib import Path\nPath('started').write_text('yes')\n")
    result = next_repo.run("run")

    assert "doing → error" in result.stdout
    assert not (next_repo.root / ".worktrees/task-1/started").exists()
    repo = Repo.open(next_repo.root)
    task = repo.find(repo.resolve("TASK-1")).task
    assert task.frontmatter.status == "error"
    assert "check command not found" in (task.section("Notes") or "")


def test_run_adds_worktree_for_existing_branch(next_repo: NextRepo):
    """`chitty run` adds a worktree for an existing ticket branch."""
    config = next_repo.root / "chitty.toml"
    config.write_text(
        config.read_text().replace("autocommit = false", 'autocommit = true\nsetup = "true"')
    )
    next_repo.git("init", "--quiet")
    next_repo.git("branch", "-M", "main")
    next_repo.git("config", "user.email", "test@example.com")
    next_repo.git("config", "user.name", "Test")
    next_repo.add("Todo")
    next_repo.git("add", "--all")
    next_repo.git("commit", "--quiet", "-m", "setup")
    next_repo.git("branch", "task-1")
    fake = next_repo.root / "bin" / "pi"
    fake.parent.mkdir()
    marker = next_repo.tmp / "cwd"
    fake.write_text(
        "#!" + sys.executable + "\nimport os, pathlib\n"
        f"pathlib.Path({str(marker)!r}).write_text(os.getcwd())\n"
    )
    fake.chmod(fake.stat().st_mode | stat.S_IXUSR)
    previous = os.environ.get("PATH", "")
    os.environ["PATH"] = f"{fake.parent}:{previous}"
    try:
        unchanged = next_repo.run("run", exit_code=1)
    finally:
        os.environ["PATH"] = previous
    assert "TASK-1 left at todo" in unchanged.stderr
    worktree = next_repo.root / ".worktrees" / "task-1"
    assert marker.read_text() == str(worktree)
    assert next_repo.git("-C", str(worktree), "branch", "--show-current").strip() == "task-1"
    branch_ticket = next((worktree / "chitty/tasks").glob("TASK-1--*.md"))
    assert "status: todo" in next_repo.git("show", f"task-1:{branch_ticket.relative_to(worktree)}")


def test_run_reviews_branch_with_changed_config(next_repo: NextRepo):
    """Review fails a branch that edits `chitty.toml` before starting the reviewer, since only
    `chitty init` on the main checkout may.
    """
    config = next_repo.root / "chitty.toml"
    config.write_text(
        config.read_text().replace("autocommit = false", 'autocommit = true\nsetup = "true"')
    )
    next_repo.git("init", "--quiet")
    next_repo.git("branch", "-M", "main")
    next_repo.git("config", "user.email", "test@example.com")
    next_repo.git("config", "user.name", "Test")
    next_repo.git("add", "chitty.toml")
    next_repo.git("commit", "--quiet", "-m", "configure")
    next_repo.run("init")
    next_repo.add("Review me")
    next_repo.git("add", "--all")
    next_repo.git("commit", "--allow-empty", "--quiet", "-m", "setup")
    next_repo.run("edit", "TASK-1", "--status", "review")
    next_repo.git("branch", "task-1")
    branch_worktree = next_repo.root / ".worktrees" / "prepare-task-1"
    next_repo.git("worktree", "add", "--quiet", str(branch_worktree), "task-1")
    branch_config = branch_worktree / "chitty.toml"
    branch_config.write_text(branch_config.read_text() + "\n# branch change\n")
    next_repo.git("-C", str(branch_worktree), "add", "chitty.toml")
    next_repo.git("-C", str(branch_worktree), "commit", "--quiet", "-m", "change config")
    next_repo.git("worktree", "remove", "--force", str(branch_worktree))
    marker = next_repo.root / "started"
    fake = next_repo.root / "bin" / "pi"
    fake.parent.mkdir()
    fake.write_text("#!" + sys.executable + "\nfrom pathlib import Path\nPath('started').touch()\n")
    fake.chmod(fake.stat().st_mode | stat.S_IXUSR)
    previous = os.environ.get("PATH", "")
    os.environ["PATH"] = f"{fake.parent}:{previous}"
    try:
        result = next_repo.run("run", "--mode", "review")
    finally:
        os.environ["PATH"] = previous

    assert result.stdout == "TASK-1: review → doing\n"
    task = Repo.open(next_repo.root).find(Repo.open(next_repo.root).resolve("TASK-1")).task
    assert (
        (task.section("Notes") or "").split("\n\n", 1)[1]
        == "Review failed (work): the branch changes `chitty.toml`; "
        "only `chitty init` on the main checkout may change it."
    )
    assert not marker.exists()


def test_run_reviews_branch_with_deleted_config(next_repo: NextRepo):
    """Review fails a branch that deletes `chitty.toml` before starting the reviewer, since only
    `chitty init` may change setup.
    """
    config = next_repo.root / "chitty.toml"
    config.write_text(
        config.read_text().replace("autocommit = false", 'autocommit = true\nsetup = "true"')
    )
    next_repo.git("init", "--quiet")
    next_repo.git("branch", "-M", "main")
    next_repo.git("config", "user.email", "test@example.com")
    next_repo.git("config", "user.name", "Test")
    next_repo.git("add", "chitty.toml")
    next_repo.git("commit", "--quiet", "-m", "configure")
    next_repo.run("init")
    next_repo.add("Review me")
    next_repo.git("add", "--all")
    next_repo.git("commit", "--allow-empty", "--quiet", "-m", "setup")
    next_repo.run("edit", "TASK-1", "--status", "review")
    next_repo.git("branch", "task-1")
    branch_worktree = next_repo.root / ".worktrees" / "prepare-task-1"
    next_repo.git("worktree", "add", "--quiet", str(branch_worktree), "task-1")
    (branch_worktree / "chitty.toml").unlink()
    next_repo.git("-C", str(branch_worktree), "add", "--all")
    next_repo.git("-C", str(branch_worktree), "commit", "--quiet", "-m", "delete config")
    next_repo.git("worktree", "remove", "--force", str(branch_worktree))
    marker = next_repo.root / "started"
    fake = next_repo.root / "bin" / "pi"
    fake.parent.mkdir()
    fake.write_text("#!" + sys.executable + "\nfrom pathlib import Path\nPath('started').touch()\n")
    fake.chmod(fake.stat().st_mode | stat.S_IXUSR)
    previous = os.environ.get("PATH", "")
    os.environ["PATH"] = f"{fake.parent}:{previous}"
    try:
        result = next_repo.run("run", "--mode", "review")
    finally:
        os.environ["PATH"] = previous

    assert result.stdout == "TASK-1: review → doing\n"
    task = Repo.open(next_repo.root).find(Repo.open(next_repo.root).resolve("TASK-1")).task
    assert (
        (task.section("Notes") or "").split("\n\n", 1)[1]
        == "Review failed (work): the branch changes `chitty.toml`; "
        "only `chitty init` on the main checkout may change it."
    )
    assert not marker.exists()


def test_run_review_compares_only_tool_chitty_in_pyproject(next_repo: NextRepo):
    """Review flags only `[tool.chitty]` changes in `pyproject.toml`, so branches may still change
    other tools' settings.
    """
    config = next_repo.root / "chitty.toml"
    pyproject = next_repo.root / "pyproject.toml"
    pyproject.write_text(
        "[tool.chitty]\n"
        + config.read_text().replace("[contexts.", "[tool.chitty.contexts.")
        + "\n[tool.other]\nvalue = 1\n"
    )
    config.unlink()
    next_repo.run("init")
    pyproject.write_text(
        pyproject.read_text().replace(
            "autocommit = false", 'autocommit = true\nreview = true\nsetup = "true"'
        )
    )
    next_repo.git("init", "--quiet")
    exclude = next_repo.root / ".git" / "info" / "exclude"
    exclude.write_text(exclude.read_text() + "\n/bin/\n")
    next_repo.git("branch", "-M", "main")
    next_repo.git("config", "user.email", "test@example.com")
    next_repo.git("config", "user.name", "Test")
    next_repo.add("Unrelated change")
    next_repo.git("add", "--all")
    next_repo.git("commit", "--quiet", "-m", "setup")
    next_repo.run("edit", "TASK-1", "--status", "review")
    next_repo.git("branch", "task-1")
    branch_worktree = next_repo.root / ".worktrees" / "prepare-task-1"
    next_repo.git("worktree", "add", "--quiet", str(branch_worktree), "task-1")
    branch_pyproject = branch_worktree / "pyproject.toml"
    branch_pyproject.write_text(branch_pyproject.read_text().replace("value = 1", "value = 2"))
    next_repo.git("-C", str(branch_worktree), "add", "pyproject.toml")
    next_repo.git("-C", str(branch_worktree), "commit", "--quiet", "-m", "change other tool")
    next_repo.git("worktree", "remove", "--force", str(branch_worktree))
    next_repo.install_fake_pi(
        "import subprocess, sys\n"
        "path = next(\n"
        "    __import__('pathlib').Path('chitty/tasks').glob(sys.argv[-1] + '--*.md')\n"
        ")\n"
        "path.write_text(path.read_text().replace('status: review', 'status: done'))\n"
        "subprocess.run(['git', 'add', str(path)], check=True)\n"
        "subprocess.run(['git', 'commit', '--quiet', '-m', 'finish'], check=True)\n"
    )
    passed = next_repo.run("run", "--ticket", "TASK-1")
    assert passed.stdout == "TASK-1: review → done\n"

    next_repo.add("Config change")
    next_repo.run("edit", "TASK-2", "--status", "review")
    next_repo.git("branch", "task-2")
    branch_worktree = next_repo.root / ".worktrees" / "prepare-task-2"
    next_repo.git("worktree", "add", "--quiet", str(branch_worktree), "task-2")
    branch_pyproject = branch_worktree / "pyproject.toml"
    branch_pyproject.write_text(
        branch_pyproject.read_text().replace("review = true", "review = false")
    )
    next_repo.git("-C", str(branch_worktree), "add", "pyproject.toml")
    next_repo.git("-C", str(branch_worktree), "commit", "--quiet", "-m", "change chitty config")
    next_repo.git("worktree", "remove", "--force", str(branch_worktree))
    result = next_repo.run("run", "--ticket", "TASK-2")
    assert result.stdout == "TASK-2: review → doing\n"
    task = Repo.open(next_repo.root).find(Repo.open(next_repo.root).resolve("TASK-2")).task
    assert (
        (task.section("Notes") or "").split("\n\n", 1)[1]
        == "Review failed (work): the branch changes `pyproject.toml`; "
        "only `chitty init` on the main checkout may change it."
    )


def test_run_agent_rejects_unknown_and_invalid_without_claiming(next_repo: NextRepo):
    """`--agent` with an unknown or invalid named command fails before any worktree or claim, so a
    typo never strands a ticket.
    """
    config = next_repo.root / "chitty.toml"
    config.write_text(
        config.read_text()
        .replace(
            'agent_command = "pi --chitty-{mode} {id}"',
            'agent_command = "pi --chitty-{mode} {id}"\n\n[agent_commands]\nclaude = "pi"',
        )
        .replace("autocommit = false", 'autocommit = true\nsetup = "true"')
    )
    next_repo.git("init", "--quiet")
    next_repo.git("branch", "-M", "main")
    next_repo.git("config", "user.email", "test@example.com")
    next_repo.git("config", "user.name", "Test")
    next_repo.add("Todo")
    next_repo.git("add", "--all")
    next_repo.git("commit", "--quiet", "-m", "setup")

    unknown = next_repo.run("run", "--agent", "missing", exit_code=1)
    assert "available names: claude" in unknown.stderr
    assert not (next_repo.root / ".worktrees").exists()
    assert (
        Repo.open(next_repo.root)
        .find(Repo.open(next_repo.root).resolve("TASK-1"))
        .task.frontmatter.status
        == "todo"
    )

    invalid = next_repo.run("run", "--agent", "claude", exit_code=1)
    assert "agent_commands.claude" in invalid.stderr
    assert not (next_repo.root / ".worktrees").exists()
    assert (
        Repo.open(next_repo.root)
        .find(Repo.open(next_repo.root).resolve("TASK-1"))
        .task.frontmatter.status
        == "todo"
    )


def test_run_refuses_unknown_option(next_repo: NextRepo):
    next_repo.check_project("true")
    next_repo.add("First")
    next_repo.git("add", "--all")
    next_repo.git("commit", "--quiet", "-m", "setup")
    marker = next_repo.root / "agent-ran"
    next_repo.install_fake_pi(
        "from pathlib import Path\n"
        f"Path({str(marker)!r}).write_text('ran')\n"
        "path, = Path('chitty/tasks').glob('*.md')\n"
        "path.write_text(path.read_text().replace('status: doing', 'status: blocked'))\n"
    )

    result = next_repo.run("run", "--check-setup", exit_code=2)

    assert "No such option" in result.stderr
    repo = Repo.open(next_repo.root)
    assert repo.find(repo.resolve("TASK-1")).task.frontmatter.status == "todo"
    assert not marker.exists()


def test_run_agent_selects_command_and_forwards_arguments(next_repo: NextRepo):
    """`--agent` picks the named command and forwards arguments after `--` but not `--agent`;
    without it the default command runs.
    """
    config = next_repo.root / "chitty.toml"
    config.write_text(
        config.read_text()
        .replace(
            'agent_command = "pi --chitty-{mode} {id}"',
            'agent_command = "fake-agent default {mode} {id}"\n\n'
            '[agent_commands]\nchosen = "fake-agent chosen {mode} {id}"',
        )
        .replace("autocommit = false", 'autocommit = true\nsetup = "true"')
    )
    next_repo.git("init", "--quiet")
    next_repo.git("branch", "-M", "main")
    next_repo.git("config", "user.email", "test@example.com")
    next_repo.git("config", "user.name", "Test")
    next_repo.add("First")
    next_repo.git("add", "--all")
    next_repo.git("commit", "--quiet", "-m", "setup")
    fake = next_repo.root / "bin" / "fake-agent"
    fake.parent.mkdir()
    fake.write_text(
        "#!" + sys.executable + "\n"
        "import subprocess, sys\n"
        "from pathlib import Path\n"
        "Path('invocation').write_text(' '.join(sys.argv[1:]))\n"
        # `glob` order depends on the filesystem, so pick the ticket being
        # worked rather than the first file.
        "path, = [p for p in Path('chitty/tasks').glob('*.md') "
        "if 'status: doing' in p.read_text()]\n"
        "path.write_text(path.read_text().replace('status: doing', 'status: blocked'))\n"
        "subprocess.run(['git', 'add', str(path)], check=True)\n"
        "subprocess.run(['git', 'commit', '--quiet', '-m', 'agent'], "
        "check=True)\n"
    )
    fake.chmod(fake.stat().st_mode | stat.S_IXUSR)
    old_path = os.environ.get("PATH", "")
    os.environ["PATH"] = f"{fake.parent}:{old_path}"
    try:
        next_repo.run("run", "--agent", "chosen", "--", "--forwarded", "value")
    finally:
        os.environ["PATH"] = old_path
    invocation = (next_repo.root / ".worktrees/task-1/invocation").read_text()
    assert "chosen work TASK-1 --forwarded value" in invocation
    assert "--agent" not in invocation

    next_repo.add("Second")
    next_repo.git("add", "--all")
    next_repo.git("commit", "--quiet", "-m", "second")
    os.environ["PATH"] = f"{fake.parent}:{old_path}"
    try:
        next_repo.run("run")
    finally:
        os.environ["PATH"] = old_path
    default_invocation = (next_repo.root / ".worktrees/task-2/invocation").read_text()
    assert "default work TASK-2" in default_invocation


def test_run_cases(next_repo: NextRepo):
    """`chitty run` handles each agent outcome (no change, repair, failed exit, interrupt, real
    change, empty queue, missing agent) without moving `main`.
    """
    # The fake agent reads descriptor 0; keep this test independent of the
    # caller's potentially open stdin while restoring it after the test.
    saved_stdin = os.dup(0)
    devnull = os.open(os.devnull, os.O_RDONLY)
    os.dup2(devnull, 0)
    next_repo.add_cleanup(os.close, saved_stdin)
    next_repo.add_cleanup(os.dup2, saved_stdin, 0)
    next_repo.add_cleanup(os.close, devnull)

    config = next_repo.root / "chitty.toml"
    config.write_text(
        config.read_text().replace("autocommit = false", 'autocommit = true\nsetup = "true"')
    )
    next_repo.git("init", "--quiet")
    next_repo.git("branch", "-M", "main")
    next_repo.git("config", "user.email", "test@example.com")
    next_repo.git("config", "user.name", "Test")
    next_repo.git("add", "chitty.toml")
    next_repo.git("commit", "--quiet", "-m", "configure")
    next_repo.run("init")
    next_repo.add("Todo")
    next_repo.git("add", "--all")
    next_repo.git("commit", "--allow-empty", "--quiet", "-m", "setup")
    main_head = next_repo.git("rev-parse", "main").strip()
    fake = next_repo.root / "bin" / "pi"
    fake.parent.mkdir()
    fake.write_text(
        "#!" + sys.executable + "\n"
        "import os, signal, subprocess, sys\n"
        "assert os.getcwd() == os.environ['EXPECTED_ROOT']\n"
        "assert sys.stdin.read() == ''\n"
        "if os.environ.get('CHANGE'):\n"
        "    path = os.environ['TASK_PATH']\n"
        "    text = open(path).read()\n"
        "    text = text.replace('status: doing', 'status: blocked')\n"
        "    text = text.replace('status: error', 'status: blocked')\n"
        "    open(path, 'w').write(text)\n"
        "    subprocess.run(['git', 'add', path], check=True)\n"
        "    subprocess.run(['git', 'commit', '--quiet', '-m', 'worker change'], check=True)\n"
        "if os.environ.get('PI_SIGNAL'):\n"
        "    signal.signal(signal.SIGINT, signal.SIG_DFL)\n"
        "    os.kill(os.getpid(), signal.SIGINT)\n"
        "if os.environ.get('PI_EXIT') or not "
        "(os.environ.get('CHANGE') or os.environ.get('PI_SIGNAL')):\n"
        "    subprocess.run(['git', 'commit', '--allow-empty', '--quiet', '-m', 'agent'], "
        "check=True)\n"
        "sys.exit(int(os.environ.get('PI_EXIT', '0')))\n"
    )
    fake.chmod(fake.stat().st_mode | stat.S_IXUSR)
    old_path = os.environ.get("PATH", "")
    main_status = next_repo.git("status", "--porcelain")
    os.environ["PATH"] = f"{fake.parent}:{old_path}"
    os.environ["EXPECTED_ROOT"] = str(next_repo.root / ".worktrees" / "task-1")
    try:
        unchanged = next_repo.run("run")
        assert unchanged.stdout == "TASK-1: doing → error\n"
        worktree = next_repo.root / ".worktrees" / "task-1"
        assert next_repo.git("-C", str(worktree), "branch", "--show-current").strip() == "task-1"
        assert (
            Repo.open(worktree).find(Repo.open(worktree).resolve("TASK-1")).task.frontmatter.status
            == "error"
        )
        main_after_claim = next_repo.git("rev-parse", "main").strip()
        assert next_repo.git("rev-list", "--count", f"{main_head}..main").strip() == "0"
        assert next_repo.git("status", "--porcelain") == main_status
        assert next_repo.git("rev-list", "--count", "main..task-1").strip() == "4"
        invalid = next_repo.run("run", "--errors")
        assert invalid.stdout == "TASK-1: error → blocked\n"
        subprocess.run(
            [str(Path(sys.executable).parent / "chitty"), "edit", "TASK-1", "-s", "error"],
            cwd=worktree,
            check=True,
            capture_output=True,
            text=True,
        )
        os.environ["PI_EXIT"] = "3"
        failed = next_repo.run("run", "--errors")
        assert failed.stdout == "TASK-1: error → error\n"
        os.environ["PI_EXIT"] = "7"
        failed = next_repo.run("run", "--errors")
        assert failed.stdout == "TASK-1: error → error\n"
        assert "cannot read usage file" not in failed.stderr
        assert int(next_repo.git("rev-list", "--count", "main..task-1").strip()) > 1
        assert next_repo.git("rev-parse", "main").strip() == main_after_claim
        os.environ.pop("PI_EXIT")
        os.environ["PI_SIGNAL"] = "1"
        interrupted = next_repo.run("run", "--errors", exit_code=130)
        assert "interrupted during agent" in interrupted.stderr
        os.environ.pop("PI_SIGNAL")
        os.environ["CHANGE"] = "1"
        os.environ["TASK_PATH"] = str(
            next_repo.root / ".worktrees" / "task-1" / "chitty/tasks/TASK-1--todo.md"
        )
        changed = next_repo.run("run", "--errors")
        assert changed.stdout == "TASK-1: error → blocked\n"
        log = next_repo.tmp / "data" / "chitty" / "usage" / "repo.jsonl"
        records = [json.loads(line) for line in log.read_text().splitlines()]
        assert records[-1]["status_after"] == "blocked"
        assert all("models" not in record for record in records)
        no_next = next_repo.run("run", exit_code=3)
        assert no_next.stdout == ""
        assert no_next.stderr == "no next ticket\n"
        next_repo.add("Again")
        os.environ["PATH"] = "/usr/bin:/bin"
        missing = next_repo.run("run", exit_code=1)
        assert "agent_command executable is not on PATH" in missing.stderr
        os.environ["PATH"] = f"{fake.parent}:{old_path}"
    finally:
        os.environ["PATH"] = old_path
        os.environ.pop("EXPECTED_ROOT", None)
        os.environ.pop("PI_EXIT", None)
        os.environ.pop("CHANGE", None)
        os.environ.pop("TASK_PATH", None)


def test_run_records_usage_outside_repository_and_appends_runs(next_repo: NextRepo):
    """Each run appends one usage record with a fixed set of fields outside the repository, so usage
    is tracked without dirtying it.
    """
    config = next_repo.root / "chitty.toml"
    config.write_text(
        config.read_text().replace("autocommit = false", 'autocommit = true\nsetup = "true"')
    )
    next_repo.git("init", "--quiet")
    next_repo.git("branch", "-M", "main")
    next_repo.git("config", "user.email", "test@example.com")
    next_repo.git("config", "user.name", "Test")
    next_repo.add("First")
    next_repo.git("add", "--all")
    next_repo.git("commit", "--quiet", "-m", "setup")
    fake = next_repo.root / "bin" / "pi"
    fake.parent.mkdir()
    fake.write_text(
        "#!" + sys.executable + "\n"
        "import pathlib, subprocess, sys\n"
        "root = pathlib.Path.cwd()\n"
        # Glob order differs between filesystems; pick the ticket being run.
        "(ticket,) = (root / 'chitty/tasks').glob(sys.argv[-1] + '--*.md')\n"
        "ticket.write_text(ticket.read_text().replace('status: doing', 'status: blocked'))\n"
        "subprocess.run(['git', 'add', str(ticket)], check=True)\n"
        "subprocess.run(['git', 'commit', '--quiet', '-m', 'worker change'], check=True)\n"
    )
    fake.chmod(fake.stat().st_mode | stat.S_IXUSR)
    old_path = os.environ.get("PATH", "")
    os.environ["PATH"] = f"{fake.parent}:{old_path}"
    try:
        assert next_repo.run("run").stdout == "TASK-1: doing → blocked\n"
        next_repo.add("Second")
        next_repo.git("add", "--all")
        next_repo.git("commit", "--quiet", "-m", "second ticket")
        assert next_repo.run("run").stdout == "TASK-2: doing → blocked\n"
    finally:
        os.environ["PATH"] = old_path

    log = next_repo.tmp / "data" / "chitty" / "usage" / "repo.jsonl"
    records = [json.loads(line) for line in log.read_text().splitlines()]
    assert len(records) == 2
    assert set(records[0]) == {
        "ticket",
        "mode",
        "actor",
        "started",
        "seconds",
        "status_before",
        "status_after",
    }
    assert records[0]["status_before"] == "doing"
    assert records[0]["status_after"] == "blocked"
    assert next_repo.git("status", "--porcelain") == ""


def test_run_without_usage_file_is_silent_and_logs_no_models(next_repo: NextRepo):
    """Agents get no `CHITTY_USAGE_FILE` and records have no `models` field, so runs never warn
    about missing model data.
    """
    config = next_repo.root / "chitty.toml"
    config.write_text(
        config.read_text().replace("autocommit = false", 'autocommit = true\nsetup = "true"')
    )
    next_repo.git("init", "--quiet")
    next_repo.git("branch", "-M", "main")
    next_repo.git("config", "user.email", "test@example.com")
    next_repo.git("config", "user.name", "Test")
    next_repo.add("First")
    next_repo.git("add", "--all")
    next_repo.git("commit", "--quiet", "-m", "setup")
    fake = next_repo.root / "bin" / "pi"
    fake.parent.mkdir()
    fake.write_text(
        "#!" + sys.executable + "\n"
        "import os, pathlib, subprocess\n"
        "report = pathlib.Path(os.environ['REPORT'])\n"
        "report.write_text(str('CHITTY_USAGE_FILE' in os.environ))\n"
        "root = pathlib.Path.cwd()\n"
        "ticket = next((root / 'chitty/tasks').glob('*.md'))\n"
        "ticket.write_text(ticket.read_text().replace('status: doing', 'status: blocked'))\n"
        "subprocess.run(['git', 'add', str(ticket)], check=True)\n"
        "subprocess.run(['git', 'commit', '--quiet', '-m', 'worker change'], check=True)\n"
    )
    fake.chmod(fake.stat().st_mode | stat.S_IXUSR)
    report = next_repo.tmp / "report.txt"
    previous = {key: os.environ.get(key) for key in ("PATH", "REPORT")}
    os.environ["PATH"] = f"{fake.parent}:{previous['PATH'] or ''}"
    os.environ["REPORT"] = str(report)
    try:
        result = next_repo.run("run")
    finally:
        for key, value in previous.items():
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value

    assert result.stdout == "TASK-1: doing → blocked\n"
    assert "cannot read usage file" not in result.stderr
    assert report.read_text() == "False"
    log = next_repo.tmp / "data" / "chitty" / "usage" / "repo.jsonl"
    records = [json.loads(line) for line in log.read_text().splitlines()]
    assert len(records) == 1
    assert "models" not in records[0]


def test_usage_log_write_failure_warns_without_raising(next_repo: NextRepo):
    """A failed usage-log write warns instead of raising, so logging problems never stop a run."""
    stderr = io.StringIO()
    with (
        patch("chitty.run._append_usage", side_effect=OSError("disk full")),
        redirect_stderr(stderr),
    ):
        _record_usage("repo", {})
    assert "warning: cannot write usage log: disk full" in stderr.getvalue()


def test_run_write_failure_warns_and_keeps_agent_exit_code(next_repo: NextRepo):
    """A usage-log failure during a run warns but still reports the agent's result, so the ticket
    outcome is not lost.
    """
    config = next_repo.root / "chitty.toml"
    config.write_text(
        config.read_text().replace("autocommit = false", 'autocommit = true\nsetup = "true"')
    )
    next_repo.git("init", "--quiet")
    next_repo.git("branch", "-M", "main")
    next_repo.git("config", "user.email", "test@example.com")
    next_repo.git("config", "user.name", "Test")
    next_repo.add("Failure")
    next_repo.git("add", "--all")
    next_repo.git("commit", "--quiet", "-m", "setup")
    fake = next_repo.root / "bin" / "pi"
    fake.parent.mkdir()
    fake.write_text(
        "#!" + sys.executable + "\nimport subprocess, sys\n"
        "subprocess.run(['git', 'commit', '--allow-empty', '--quiet', '-m', 'agent'], "
        "check=True)\n"
        "sys.exit(7)\n"
    )
    fake.chmod(fake.stat().st_mode | stat.S_IXUSR)
    previous = os.environ.get("PATH", "")
    os.environ["PATH"] = f"{fake.parent}:{previous}"
    stderr = io.StringIO()
    try:
        with (
            patch("chitty.run._append_usage", side_effect=OSError("disk full")),
            redirect_stderr(stderr),
        ):
            result = next_repo.run("run")
    finally:
        os.environ["PATH"] = previous
    assert "doing → error" in result.stdout
    assert "warning: cannot write usage log: disk full" in result.stderr


def test_run_logs_under_project_added_by_setup_refresh(next_repo: NextRepo):
    """Usage is logged under the project name that setup refresh adds, so the first run in an older
    repository logs in the right place.
    """
    config = next_repo.root / "chitty.toml"
    config.write_text(
        config.read_text().replace("autocommit = false", 'autocommit = true\nsetup = "true"')
    )
    next_repo.git("init", "--quiet")
    next_repo.git("branch", "-M", "main")
    next_repo.git("config", "user.email", "test@example.com")
    next_repo.git("config", "user.name", "Test")
    next_repo.add("First")
    next_repo.git("add", "--all")
    next_repo.git("commit", "--quiet", "-m", "setup")
    fake = next_repo.root / "bin" / "pi"
    fake.parent.mkdir()
    fake.write_text(
        "#!" + sys.executable + "\n"
        "import pathlib, subprocess, sys\n"
        "root = pathlib.Path.cwd()\n"
        # Glob order differs between filesystems; pick the ticket being run.
        "(ticket,) = (root / 'chitty/tasks').glob(sys.argv[-1] + '--*.md')\n"
        "ticket.write_text(ticket.read_text().replace('status: doing', 'status: blocked'))\n"
        "subprocess.run(['git', 'add', str(ticket)], check=True)\n"
        "subprocess.run(['git', 'commit', '--quiet', '-m', 'worker change'], check=True)\n"
    )
    fake.chmod(fake.stat().st_mode | stat.S_IXUSR)
    previous = os.environ.get("PATH", "")
    os.environ["PATH"] = f"{fake.parent}:{previous}"
    try:
        assert Repo.open(next_repo.root).config.project is None
        assert next_repo.run("run").stdout == "TASK-1: doing → blocked\n"
    finally:
        os.environ["PATH"] = previous

    assert Repo.open(next_repo.root).config.project == "repo"
    log = next_repo.tmp / "data" / "chitty" / "usage" / "repo.jsonl"
    assert len(log.read_text().splitlines()) == 1


def test_run_forwards_arguments_and_uses_a_fresh_actor_per_invocation(next_repo: NextRepo):
    """Each run gives its agent and the agent's children one fresh `CHITTY_ACTOR` and no session ID,
    so history tells runs apart.
    """
    config = next_repo.root / "chitty.toml"
    config.write_text(
        config.read_text()
        .replace(
            "autocommit = false",
            'autocommit = true\nsetup = "true"',
        )
        .replace(
            'agent_command = "pi --chitty-{mode} {id}"',
            'agent_command = "pi -p {prompt}"',
        )
    )
    next_repo.git("init", "--quiet")
    next_repo.git("branch", "-M", "main")
    next_repo.git("config", "user.email", "test@example.com")
    next_repo.git("config", "user.name", "Test")
    next_repo.add("First")
    next_repo.git("add", "--all")
    next_repo.git("commit", "--quiet", "-m", "setup")
    fake = next_repo.root / "bin" / "pi"
    fake.parent.mkdir()
    with (next_repo.root / ".git" / "info" / "exclude").open("a") as exclude:
        exclude.write("\npi-arguments\nrun-actor\nchild-actor\npi-session-id\n")
    fake.write_text(
        "#!" + sys.executable + "\n"
        "import os, pathlib, re, subprocess, sys\n"
        "root = pathlib.Path(os.getcwd())\n"
        "(root / 'pi-arguments').write_text(repr(sys.argv[1:]))\n"
        "(root / 'run-actor').write_text(os.environ['CHITTY_ACTOR'])\n"
        "subprocess.run([sys.executable, '-c', \"import os,pathlib; "
        "pathlib.Path('child-actor').write_text(os.environ['CHITTY_ACTOR'])\"], check=True)\n"
        "(root / 'pi-session-id').write_text(os.environ.get('CHITTY_PI_SESSION_ID', ''))\n"
        "os.environ['CLAUDE_CODE_SESSION_ID'] = 'agent-session'\n"
        "chitty = str(pathlib.Path(sys.executable).with_name('chitty'))\n"
        "ticket = re.search(r'TASK-\\d+', sys.argv[2]).group()\n"
        "subprocess.run([chitty, 'edit', ticket, '--status', 'blocked', "
        "'--note', 'fake agent write'], check=True, stdout=subprocess.DEVNULL)\n"
    )
    fake.chmod(fake.stat().st_mode | stat.S_IXUSR)
    previous = {
        name: os.environ.get(name) for name in ("PATH", "CHITTY_ACTOR", "CLAUDE_CODE_SESSION_ID")
    }
    os.environ["PATH"] = f"{fake.parent}:{previous['PATH']}"
    os.environ["CHITTY_ACTOR"] = "fixed-actor"
    os.environ["CLAUDE_CODE_SESSION_ID"] = "fixed-session"
    try:
        with patch(
            "chitty.run.uuid4",
            side_effect=[
                UUID("00000000-0000-0000-0000-000000000001"),
                UUID("00000000-0000-0000-0000-000000000002"),
            ],
        ):
            assert next_repo.run("run", "--", "--from-test").stdout == "TASK-1: doing → blocked\n"
            worktree = next_repo.root / ".worktrees" / "task-1"
            pi_arguments = (worktree / "pi-arguments").read_text()
            assert "['-p'," in pi_arguments
            assert "Work only on Chitty ticket TASK-1" in pi_arguments
            assert "'--from-test'" in pi_arguments
            history = (
                Repo.open(worktree)
                .find(Repo.open(worktree).resolve("TASK-1"))
                .task.section("History")
            )
            assert history is not None
            actors = {
                line.split()[2]
                for line in history.splitlines()
                if "todo → doing" in line or "doing → blocked" in line
            }
            assert len(actors) == 1
            first_actor = (worktree / "run-actor").read_text()
            assert first_actor == next(iter(actors))
            assert (worktree / "child-actor").read_text() == first_actor
            assert (worktree / "pi-session-id").read_text() == ""

            os.environ["CHITTY_ACTOR"] = "test-agent"
            next_repo.add("Second")
            next_repo.git("add", "--all")
            next_repo.git("commit", "--quiet", "-m", "add second ticket")
            os.environ["CHITTY_ACTOR"] = "fixed-actor"
            os.environ["CLAUDE_CODE_SESSION_ID"] = "fixed-session"
            assert next_repo.run("run").stdout == "TASK-2: doing → blocked\n"
            second = next_repo.root / ".worktrees" / "task-2"
            second_history = (
                Repo.open(second).find(Repo.open(second).resolve("TASK-2")).task.section("History")
            )
            assert second_history is not None
            second_actor = second_history.splitlines()[-1].split()[2]
            second_run_actor = (second / "run-actor").read_text()
            assert second_actor == second_run_actor
            assert (second / "child-actor").read_text() == second_run_actor
            assert first_actor != second_run_actor
            assert "fixed-actor" not in {second_actor}
            assert (second / "pi-session-id").read_text() == ""
    finally:
        for name, value in previous.items():
            if value is None:
                os.environ.pop(name, None)
            else:
                os.environ[name] = value


def test_run_leaves_pending_inbox_suggestions_unpulled(next_repo: NextRepo):
    """`chitty run` leaves pending inbox suggestions alone, so only a person decides when they
    become tickets.
    """
    config = next_repo.root / "chitty.toml"
    config.write_text(
        config.read_text()
        .replace('project = "chitty"\n', "")
        .replace("autocommit = false", 'autocommit = true\nproject = "demo"\nsetup = "true"')
    )
    next_repo.git("init", "--quiet")
    next_repo.git("branch", "-M", "main")
    next_repo.git("config", "user.email", "test@example.com")
    next_repo.git("config", "user.name", "Test")
    next_repo.add("Todo")
    next_repo.git("add", "--all")
    next_repo.git("commit", "--quiet", "-m", "setup")
    pending = suggest("demo", "Pending suggestion", None, True, next_repo.root)
    fake = next_repo.root / "bin" / "pi"
    fake.parent.mkdir()
    fake.write_text("#!" + sys.executable + "\n")
    fake.chmod(fake.stat().st_mode | stat.S_IXUSR)
    previous = os.environ.get("PATH", "")
    os.environ["PATH"] = f"{fake.parent}:{previous}"
    try:
        next_repo.run("run", exit_code=1)
    finally:
        os.environ["PATH"] = previous
    assert pending.exists()
    titles = [item.task.frontmatter.title for item in Repo.open(next_repo.root).all_tasks()]
    assert titles == ["Todo"]


def test_run_runs_setup_before_claim_and_leaves_review_unchanged(next_repo: NextRepo):
    """`chitty run` runs `setup` once before claiming, as arguments not a shell line, and passes the
    role guide as the prompt for work and review.
    """
    setup = next_repo.root / "setup.py"
    setup.write_text(
        "from pathlib import Path\n"
        "import sys\n"
        "assert sys.argv[1:] == ['&&', 'touch', 'interpreted']\n"
        "ticket = Path('chitty/tasks/TASK-1--todo.md')\n"
        "if 'status: todo' in ticket.read_text():\n"
        "    assert ticket.read_text().count('status: todo') == 1\n"
        "count = int(Path('setup-ran').read_text()) if Path('setup-ran').exists() else 0\n"
        "Path('setup-ran').write_text(str(count + 1))\n"
    )
    config = next_repo.root / "chitty.toml"
    config.write_text(
        config.read_text()
        .replace(
            "autocommit = false",
            f'autocommit = true\nsetup = "{sys.executable} {setup} && touch interpreted"',
        )
        .replace(
            'agent_command = "pi --chitty-{mode} {id}"',
            'agent_command = "~/bin/fake-agent \\"{prompt}\\""',
        )
    )
    next_repo.git("init", "--quiet")
    next_repo.git("branch", "-M", "main")
    next_repo.git("config", "user.email", "test@example.com")
    next_repo.git("config", "user.name", "Test")
    (next_repo.root / ".gitignore").write_text(
        "setup-ran\npi-ran\nagent-arguments-*\ninterpreted\n"
    )
    next_repo.add("Todo")
    next_repo.git("add", "--all")
    next_repo.git("commit", "--quiet", "-m", "setup")
    fake = next_repo.tmp / "home" / "bin" / "fake-agent"
    fake.parent.mkdir(parents=True)
    fake.write_text(
        "#!" + sys.executable + "\n"
        "from pathlib import Path\n"
        "import os, sys\n"
        "status = Path('chitty/tasks/TASK-1--todo.md').read_text()\n"
        "name = 'work' if 'status: doing' in status else 'review'\n"
        # A continued session appends `-c` after a continuation prompt.
        "if sys.argv[2:] == ['-c']:\n"
        "    assert sys.argv[1].split('\\n\\n', 1)[1].startswith('Continue ')\n"
        "else:\n"
        "    assert sys.argv[2:] == []\n"
        "    assert '\\n' in sys.argv[1]\n"
        "    Path('agent-arguments-' + name).write_text(repr(sys.argv[1:]))\n"
        "assert os.getcwd() == os.environ['EXPECTED_ROOT']\n"
        "assert Path('setup-ran').read_text() in {'1', '2', '3'}\n"
        "Path('pi-ran').write_text('yes')\n"
        "import subprocess\n"
        "subprocess.run(['git', 'commit', '--allow-empty', '-qm', 'agent'], check=True)\n"
    )
    fake.chmod(fake.stat().st_mode | stat.S_IXUSR)
    previous = os.environ.get("PATH", "")
    previous_root = os.environ.get("EXPECTED_ROOT")
    worktree = next_repo.root / ".worktrees" / "task-1"
    os.environ["PATH"] = f"{fake.parent}:{previous}"
    os.environ["EXPECTED_ROOT"] = str(worktree)
    try:
        result = next_repo.run("run")
        repeated = next_repo.run("run", exit_code=3)
    finally:
        os.environ["PATH"] = previous
        if previous_root is None:
            os.environ.pop("EXPECTED_ROOT", None)
        else:
            os.environ["EXPECTED_ROOT"] = previous_root
    assert result.stdout == "TASK-1: doing → error\n"
    assert repeated.stderr == "no next ticket\n"
    assert (worktree / "pi-ran").exists()
    assert (worktree / "agent-arguments-work").read_text() == repr(
        [
            session_marker("work", "TASK-1", "repo")
            + "\n\n"
            + guide("work", "TASK-1", directory=Path.cwd(), workflow="runner")
        ]
    )
    assert (worktree / "setup-ran").read_text() == "1"
    assert not (worktree / "interpreted").exists()

    next_repo.git("worktree", "remove", "--force", str(worktree))
    next_repo.git("branch", "-D", "task-1")
    next_repo.run("edit", "TASK-1", "--status", "review")
    next_repo.git("worktree", "add", "--quiet", "-b", "task-1", str(worktree))
    os.environ["PATH"] = f"{fake.parent}:{previous}"
    os.environ["EXPECTED_ROOT"] = str(worktree)
    try:
        review = next_repo.run("run")
    finally:
        os.environ["PATH"] = previous
        os.environ.pop("EXPECTED_ROOT", None)
    assert review.stdout == "TASK-1: review → error\n"
    review_prompt = (worktree / "agent-arguments-review").read_text()
    assert review_prompt == repr(
        [
            session_marker("review", "TASK-1", "repo")
            + "\n\n"
            + guide("review", "TASK-1", directory=Path.cwd(), workflow="runner")
        ]
    )
    assert '"' in review_prompt
    assert (
        Repo.open(worktree).find(Repo.open(worktree).resolve("TASK-1")).task.frontmatter.status
        == "error"
    )


def test_run_from_linked_worktree_refuses_older_main_setup(next_repo: NextRepo):
    """`chitty run` from a linked worktree refuses when `main` has older setup, so setup is only
    upgraded from the main checkout.
    """
    config = next_repo.root / "chitty.toml"
    config.write_text(
        config.read_text().replace("autocommit = false", 'autocommit = true\nsetup = "true"')
    )
    next_repo.git("init", "--quiet")
    next_repo.git("branch", "-M", "main")
    next_repo.git("config", "user.email", "test@example.com")
    next_repo.git("config", "user.name", "Test")
    next_repo.add("Todo")
    next_repo.git("add", "--all")
    next_repo.git("commit", "--quiet", "-m", "setup")
    worktree = next_repo.tmp / "worker"
    next_repo.git("worktree", "add", "--quiet", "-b", "worker", str(worktree))
    next_repo.add_cleanup(next_repo.git, "worktree", "remove", "--force", str(worktree))
    config.write_text(config.read_text().replace(CHITTY_VERSION, "0.0.1"))
    next_repo.git("add", "chitty.toml")
    next_repo.git("commit", "--quiet", "-m", "older setup")
    before = next_repo.git("rev-parse", "HEAD")
    main_config = config.read_text()
    marker = next_repo.tmp / "agent-started"
    fake = next_repo.root / "bin" / "pi"
    fake.parent.mkdir()
    fake.write_text(
        "#!" + sys.executable + "\n"
        "from pathlib import Path\n"
        "Path(" + repr(str(marker)) + ").touch()\n"
    )
    fake.chmod(fake.stat().st_mode | stat.S_IXUSR)
    previous_path = os.environ.get("PATH", "")
    os.environ["PATH"] = f"{fake.parent}:{previous_path}"
    previous_cwd = os.getcwd()
    os.chdir(worktree)
    try:
        result = next_repo.run("run", exit_code=1)
    finally:
        os.chdir(previous_cwd)
        os.environ["PATH"] = previous_path
    assert CHITTY_VERSION in result.stderr
    assert "0.0.1" in result.stderr
    assert "from the main checkout" in result.stderr
    assert next_repo.git("rev-parse", "HEAD") == before
    assert config.read_text() == main_config
    assert not marker.exists()


def test_run_from_another_worktree_uses_the_branch_not_main(next_repo: NextRepo):
    """`chitty run` started in another worktree works the ticket on its own branch, so the newer
    branch copy is used.
    """
    config = next_repo.root / "chitty.toml"
    config.write_text(
        config.read_text().replace("autocommit = false", 'autocommit = true\nsetup = "true"')
    )
    next_repo.git("init", "--quiet")
    next_repo.git("branch", "-M", "main")
    next_repo.git("config", "user.email", "test@example.com")
    next_repo.git("config", "user.name", "Test")
    next_repo.add("Todo")
    next_repo.git("add", "--all")
    next_repo.git("commit", "--quiet", "-m", "setup")
    next_repo.git("checkout", "--quiet", "-b", "task-1")
    next_repo.run("edit", "TASK-1", "--note", "newer copy on task-1")
    next_repo.git("checkout", "--quiet", "main")
    other = next_repo.tmp / "other"
    next_repo.git("worktree", "add", "--quiet", "-b", "other", str(other))
    next_repo.add_cleanup(next_repo.git, "worktree", "remove", "--force", str(other))
    fake = next_repo.root / "bin" / "pi"
    fake.parent.mkdir()
    fake.write_text(
        "#!" + sys.executable + "\n"
        "import os, subprocess\n"
        "assert os.getcwd() == os.environ['EXPECTED_ROOT']\n"
        "path = 'chitty/tasks/TASK-1--todo.md'\n"
        "text = open(path).read().replace('status: doing', 'status: blocked')\n"
        "open(path, 'w').write(text)\n"
        "subprocess.run(['git', 'add', path], check=True)\n"
        "subprocess.run(['git', 'commit', '--quiet', '-m', 'worker change'], check=True)\n"
    )
    fake.chmod(fake.stat().st_mode | stat.S_IXUSR)
    previous_path = os.environ.get("PATH", "")
    previous_root = os.environ.get("EXPECTED_ROOT")
    target = next_repo.root / ".worktrees" / "task-1"
    os.environ["PATH"] = f"{fake.parent}:{previous_path}"
    os.environ["EXPECTED_ROOT"] = str(target)
    previous_cwd = os.getcwd()
    os.chdir(other)
    try:
        result = next_repo.run("run")
    finally:
        os.chdir(previous_cwd)
        os.environ["PATH"] = previous_path
        if previous_root is None:
            os.environ.pop("EXPECTED_ROOT", None)
        else:
            os.environ["EXPECTED_ROOT"] = previous_root
    assert "latest committed version is on branch main" not in result.stderr
    assert next_repo.git("-C", str(target), "branch", "--show-current").strip() == "task-1"


def test_run_leaves_an_uncommitted_ticket_in_main_alone(next_repo: NextRepo):
    """`chitty run` does not overwrite an uncommitted ticket edit in the main checkout, so a
    person's edit in progress is safe.
    """
    config = next_repo.root / "chitty.toml"
    config.write_text(
        config.read_text().replace("autocommit = false", 'autocommit = true\nsetup = "true"')
    )
    next_repo.git("init", "--quiet")
    next_repo.git("branch", "-M", "main")
    next_repo.git("config", "user.email", "test@example.com")
    next_repo.git("config", "user.name", "Test")
    next_repo.add("Todo")
    next_repo.git("add", "--all")
    next_repo.git("commit", "--quiet", "-m", "setup")
    fake = next_repo.root / "bin" / "pi"
    fake.parent.mkdir()
    fake.write_text("#!" + sys.executable + "\n")
    fake.chmod(fake.stat().st_mode | stat.S_IXUSR)
    ticket = next_repo.root / "chitty/tasks/TASK-1--todo.md"
    ticket.write_text(ticket.read_text().replace("Description.", "Description changed."))
    previous = os.environ.get("PATH", "")
    os.environ["PATH"] = f"{fake.parent}:{previous}"
    try:
        next_repo.run("run", exit_code=1)
    finally:
        os.environ["PATH"] = previous
    assert "Description changed." in ticket.read_text()
    assert "status: todo" in ticket.read_text()
    assert (next_repo.root / ".worktrees/task-1").exists()


def test_error_tickets_need_explicit_repair_and_repair_updates_main_state(next_repo: NextRepo):
    """`error` tickets are skipped by `next` and `--ticket` and need `--errors`, and a repair moves
    the ticket on, so broken tickets do not loop.
    """
    config = next_repo.root / "chitty.toml"
    config.write_text(
        config.read_text().replace("autocommit = false", 'autocommit = true\nsetup = "true"')
    )
    next_repo.git("init", "--quiet")
    next_repo.git("branch", "-M", "main")
    next_repo.git("config", "user.email", "test@example.com")
    next_repo.git("config", "user.name", "Test")
    next_repo.add("Broken", status="error")
    next_repo.git("add", "--all")
    next_repo.git("commit", "--quiet", "-m", "setup")
    assert next_repo.run("next", exit_code=3).stderr == "no next ticket\n"
    next_repo.run("run", "--ticket", "TASK-1", exit_code=1)

    next_repo.install_fake_pi(
        "from pathlib import Path\n"
        "import subprocess\n"
        "path = next(Path('chitty/tasks').glob('*.md'))\n"
        "path.write_text(path.read_text().replace('status: error', 'status: review'))\n"
        "subprocess.run(['git', 'add', str(path)], check=True)\n"
        "subprocess.run(['git', 'commit', '--quiet', '-m', 'repair'], check=True)\n"
        "Path('repair.py').write_text('fixed = True\\n')\n"
        "subprocess.run(['git', 'add', 'repair.py'], check=True)\n"
        "subprocess.run(['git', 'commit', '--quiet', '-m', 'Task: TASK-1'], check=True)\n"
    )
    result = next_repo.run("run", "--errors")
    assert result.stdout == "TASK-1: error → review\n", result.stderr
    assert next_repo.json("show", "TASK-1")["status"] == "review"


def test_next_label_cli_and_mcp(next_repo: NextRepo):
    next_repo.add("Higher", priority="high")
    chosen = next_repo.add("Matching", labels=["x"])
    assert chosen in next_repo.run("next", "-l", "x").output
    result = asyncio.run(create_server(Path.cwd()).call_tool("next", {"label": ["x"]}))
    assert isinstance(result, CallToolResult)
    assert result.structured_content is not None
    assert result.structured_content.get("result", result.structured_content)["id"] == chosen
    assert (
        "2 eligible tickets excluded by labels"
        in next_repo.run("next", "-l", "missing", exit_code=3).stderr
    )
