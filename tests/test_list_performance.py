import os
import string
import subprocess
import sys
import tempfile
from datetime import date
from pathlib import Path

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from chitty.config import CHITTY_VERSION
from chitty.ids import TaskId
from chitty.store import ChittyError, Edit, Repo
from tests import examples
from tests.conftest import RepoDirs

SCAN_CONFIG = (
    "format = 1\n"
    'default_context = "tasks"\n'
    f'chitty_version = "{CHITTY_VERSION}"\n'
    "review = false\n"
    "autocommit = false\n"
    'check = "true"\n'
    "[contexts.tasks]\n"
    'prefix = "TASK"\n'
    "[contexts.backlog]\n"
    'prefix = "BACK"\n'
)
# One or two scans of each of the fixture's 4 context directories.
GIT_CALLS_PER_TICKET_BRANCH = 5
MIN_SCANS = 4
MAX_SCANS = 8
COUNT_SCANS = (
    "import chitty.store as store\n"
    "calls = []\n"
    "original = store.scan\n"
    "def counting(*args, **kwargs):\n"
    "    calls.append(1)\n"
    "    return original(*args, **kwargs)\n"
    "store.scan = counting\n"
)
LIST_SCRIPT = COUNT_SCANS + (
    "from chitty.cli import cli\n"
    "import io, contextlib\n"
    "with contextlib.redirect_stdout(io.StringIO()):\n"
    "    cli(['list'], standalone_mode=False)\n"
    "print(len(calls))\n"
)
LOOKUP_SCRIPT = COUNT_SCANS + (
    "from pathlib import Path\n"
    "from chitty.ids import TaskId\n"
    "repo = store.Repo.open(Path.cwd())\n"
    "for task_id in repo.ticket_ids():\n"
    "    repo.lookup(task_id)\n"
    "found = repo.lookup(TaskId('TASK', 2))\n"
    "print(len(calls))\n"
    "print(found.task.frontmatter.title)\n"
)
DIRECTORIES = ("backlog", "backlog/archive", "tasks", "tasks/archive")
PROPERTY_IDS = [TaskId("TASK", n) for n in range(1, 6)] + [TaskId("BACK", n) for n in range(1, 4)]


def ticket_text(title: str, status: str = "todo") -> str:
    return (
        f"---\ntitle: {title}\nstatus: {status}\npriority: medium\ncreated: 2026-11-23\n---\n"
        "\n## Description\n\nFixture.\n"
    )


def git(root: Path, *args: str) -> None:
    subprocess.run(
        ["git", "-c", "user.name=Test", "-c", "user.email=test@example.com", *args],
        cwd=root,
        check=True,
        capture_output=True,
        text=True,
    )


def write_ticket_dirs(root: Path) -> None:
    (root / "chitty.toml").write_text(SCAN_CONFIG)
    for name in ("tasks", "tasks/archive", "backlog"):
        (root / "chitty" / name).mkdir(parents=True, exist_ok=True)


def test_dependency_filename_parsing_scales_linearly(repo: RepoDirs):
    """`chitty list` parses dependency filenames in roughly linear time, so boards with many
    dependencies stay fast.
    """
    counts = [_dependency_parse_count(repo, n) for n in (10, 40)]
    assert counts[1] <= 8 * counts[0], counts


def _dependency_parse_count(repo: RepoDirs, n: int) -> int:
    root = repo.tmp / f"dependencies-{n}"
    root.mkdir()
    write_ticket_dirs(root)
    tasks = root / "chitty/tasks"
    for number in range(1, n + 1):
        dependencies = [] if number == 1 else ["TASK-1"]
        (tasks / f"TASK-{number}--task.md").write_text(
            _task(f"Task {number}", "todo", dependencies)
        )
    git(root, "init", "-b", "main")
    git(root, "add", ".")
    git(root, "commit", "-m", "setup")
    script = (
        "import chitty.ids as ids\n"
        "calls = []\n"
        "original = ids.parse_filename\n"
        "def counting(*args, **kwargs):\n"
        "    calls.append(1)\n"
        "    return original(*args, **kwargs)\n"
        "ids.parse_filename = counting\n"
        "from chitty.cli import cli\n"
        "import io, contextlib\n"
        "with contextlib.redirect_stdout(io.StringIO()):\n"
        "    cli(['list'], standalone_mode=False)\n"
        "print(len(calls))\n"
    )
    result = subprocess.run(
        [sys.executable, "-c", script], cwd=root, capture_output=True, text=True, check=True
    )
    return int(result.stdout.strip())


def test_list_git_trace_is_constant_in_task_count(repo: RepoDirs):
    """`chitty list` runs the same number of git commands however many tickets exist, so listing
    stays fast as the board grows.
    """
    counts = [_list_git_calls(repo, task_count) for task_count in (2, 10)]
    assert counts[0] == counts[1]


def test_next_git_trace_is_constant_in_task_count(repo: RepoDirs):
    """`chitty next` runs the same number of git commands however many tickets exist, so runners
    stay fast as the board grows.
    """
    counts = [_list_git_calls(repo, task_count, command="next") for task_count in (2, 10)]
    assert counts[0] == counts[1]


def test_lookup_git_trace_is_constant_in_task_count(repo: RepoDirs):
    """Looking up every ticket runs a fixed number of git commands, so lookups share one index
    instead of asking git per ticket.
    """
    counts = [_lookup_git_calls(repo, count) for count in (2, 10)]
    assert counts[0] == counts[1]


def _lookup_git_calls(repo: RepoDirs, task_count: int) -> int:
    root = repo.tmp / f"lookup-{task_count}"
    root.mkdir()
    (root / "chitty.toml").write_text((repo.root / "chitty.toml").read_text())
    tasks = root / "chitty" / "tasks"
    tasks.mkdir(parents=True)
    for number in range(1, task_count + 1):
        (tasks / f"TASK-{number}--task.md").write_text(_task("Task", "todo", []))
    _git(root, "init", "-b", "main")
    _git(root, "add", ".")
    _git(
        root,
        "-c",
        "user.name=Test",
        "-c",
        "user.email=test@example.com",
        "commit",
        "-m",
        "setup",
    )
    trace = root / "git-trace.log"
    environment = os.environ.copy()
    environment["GIT_TRACE"] = str(trace)
    script = (
        "from pathlib import Path; from chitty.store import Repo; "
        "repo = Repo.open(Path.cwd()); ids = repo.ticket_ids(); "
        "found = [repo.lookup(task_id) for task_id in ids]; "
        "print(len(ids), sum(item is not None for item in found))"
    )
    result = subprocess.run(
        [sys.executable, "-c", script],
        cwd=root,
        env=environment,
        capture_output=True,
        text=True,
        check=True,
    )
    assert result.stdout.strip() == f"{task_count} {task_count}"
    return sum("trace: built-in: git" in line for line in trace.read_text().splitlines())


def _list_git_calls(repo: RepoDirs, task_count: int, *, command: str = "list") -> int:
    root = repo.tmp / f"{command}-repo-{task_count}"
    root.mkdir()
    (root / "chitty.toml").write_text(
        "format = 1\n"
        'default_context = "tasks"\n'
        f'chitty_version = "{CHITTY_VERSION}"\n'
        "review = false\n"
        "autocommit = false\n"
        'workflow = "runner"\n'
        'check = "true"\n'
        "[contexts.tasks]\n"
        'prefix = "TASK"\n'
    )
    tasks = root / "chitty" / "tasks"
    tasks.mkdir(parents=True)
    (tasks / "TASK-1--done.md").write_text(_task("Done", "done", []))
    for number in range(2, task_count + 2):
        status = "planning" if number % 2 == 0 else "todo"
        (tasks / f"TASK-{number}--{status}.md").write_text(
            _task(f"Dependent {number}", status, ["TASK-1", "TASK-1000"])
        )
    blocker_status = "todo" if command == "next" else "planning"
    (tasks / "TASK-1000--planning.md").write_text(_task("Blocker", blocker_status, []))
    _git(root, "init", "-b", "main")
    _git(root, "add", ".")
    _git(
        root,
        "-c",
        "user.name=Test",
        "-c",
        "user.email=test@example.com",
        "commit",
        "-m",
        "setup",
    )
    trace = root / "git-trace.log"
    environment = os.environ.copy()
    environment.update(CHITTY_ACTOR="test-agent", GIT_TRACE=str(trace))
    result = subprocess.run(
        [sys.executable, "-c", "from chitty.cli import main; main()", command],
        check=False,
        cwd=root,
        env=environment,
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, result.stderr
    assert result.stderr == ""
    if command == "list":
        assert " | blocking" in next(
            line for line in result.stdout.splitlines() if line.startswith("TASK-1000 ")
        )
    else:
        assert result.stdout == "work TASK-1000\n"
    return sum("trace: built-in: git" in line for line in trace.read_text().splitlines())


def _git(root, *args: str) -> None:
    subprocess.run(["git", *args], cwd=root, check=True, capture_output=True, text=True)


def _task(title: str, status: str, dependencies: list[str]) -> str:
    depends = f"depends_on: [{', '.join(dependencies)}]\n" if dependencies else ""
    return (
        f"---\ntitle: {title}\nstatus: {status}\n{depends}created: 2026-11-08\n---\n"
        "\n## Description\n\nDescription.\n"
    )


def test_git_calls_per_other_branch(repo: RepoDirs):
    """Each extra non-ticket branch costs `chitty list` exactly two git commands, so plan branches
    add only a small fixed cost.
    """
    counts = []
    for branch_count in (1, 3):
        root, _ = _fixture(repo, branch_count + 1)
        for number in range(branch_count):
            worktree = repo.tmp / f"other-{branch_count}-{number}"
            git(root, "worktree", "add", "-b", f"plan/{number}", str(worktree), "main")
            (worktree / "other").write_text(str(number))
            git(worktree, "add", ".")
            git(worktree, "commit", "-m", "other")
        trace = root / "trace.log"
        environment = os.environ.copy()
        environment.update(CHITTY_ACTOR="test-agent", GIT_TRACE=str(trace))
        subprocess.run(
            [sys.executable, "-c", "from chitty.cli import main; main()", "list"],
            cwd=root,
            env=environment,
            capture_output=True,
            text=True,
            check=True,
        )
        counts.append(
            sum("trace: built-in: git" in line for line in trace.read_text().splitlines())
        )
    assert counts[1] - counts[0] == 2, counts


def test_git_calls_per_unmerged_ticket_branch(repo: RepoDirs):
    """Each unmerged ticket branch costs `chitty list` a fixed number of git commands, so the cost
    grows linearly and regressions show.
    """
    counts = []
    for branch_count in (1, 3):
        root, _ = _fixture(repo, branch_count + 1)
        for number in range(3, branch_count + 2):
            worktree = repo.tmp / f"trace-wt-{branch_count}-{number}"
            git(root, "worktree", "add", "-b", f"task-{number}", str(worktree), "main")
            (worktree / f"chitty/tasks/TASK-{number}--ticket.md").write_text(
                ticket_text(f"Branch {number}")
            )
            git(worktree, "add", ".")
            git(worktree, "commit", "-m", "branch copy")
        trace = root / "trace.log"
        environment = os.environ.copy()
        environment.update(CHITTY_ACTOR="test-agent", GIT_TRACE=str(trace))
        subprocess.run(
            [sys.executable, "-c", "from chitty.cli import main; main()", "list"],
            cwd=root,
            env=environment,
            capture_output=True,
            text=True,
            check=True,
        )
        counts.append(
            sum("trace: built-in: git" in line for line in trace.read_text().splitlines())
        )
    assert counts[1] - counts[0] == 2 * GIT_CALLS_PER_TICKET_BRANCH, counts


def test_cat_file_runs_are_constant_in_branch_count(repo: RepoDirs):
    """`chitty list` reads branch copies in one `git cat-file --batch`, so more branches do not mean
    more `cat-file` processes.
    """
    counts = []
    for branch_count in (1, 3):
        root, _ = _fixture(repo, branch_count + 1)
        for number in range(3, branch_count + 2):
            worktree = repo.tmp / f"wt-{branch_count}-{number}"
            git(root, "worktree", "add", "-b", f"task-{number}", str(worktree), "main")
            (worktree / f"chitty/tasks/TASK-{number}--ticket.md").write_text(
                ticket_text(f"Branch {number}")
            )
            git(worktree, "add", ".")
            git(worktree, "commit", "-m", "branch copy")
        trace = root / "trace.log"
        environment = os.environ.copy()
        environment.update(CHITTY_ACTOR="test-agent", GIT_TRACE=str(trace))
        subprocess.run(
            [sys.executable, "-c", "from chitty.cli import main; main()", "list"],
            cwd=root,
            env=environment,
            capture_output=True,
            text=True,
            check=True,
        )
        counts.append(
            sum("trace: built-in: git cat-file" in line for line in trace.read_text().splitlines())
        )
    assert counts[0] == counts[1], counts


def test_other_ticket_branch_blob_need_not_be_utf8(repo: RepoDirs):
    """Lookups ignore a non-UTF-8 copy of another ticket on a ticket branch, so a branch only
    supplies its own ticket and a bad blob cannot break the board.
    """
    root, worktree = _fixture(repo, 2)
    (worktree / "chitty/tasks/TASK-1--ticket.md").write_bytes(b"\xff")
    git(worktree, "add", ".")
    git(worktree, "commit", "-m", "invalid unrelated blob")
    store = Repo.open(root)
    first = store.lookup(TaskId("TASK", 1))
    second = store.lookup(TaskId("TASK", 2))
    assert first is not None and second is not None
    assert first.task.frontmatter.title == "Ticket 1"
    assert second.task.frontmatter.title == "Branch copy"


def test_list_scans_are_constant_in_ticket_count(repo: RepoDirs):
    """`chitty list` scans the ticket directories a fixed number of times whatever the ticket count,
    so the index is built once and reused.
    """
    counts = [_scans(repo, n, LIST_SCRIPT)[0] for n in (2, 20)]
    assert counts[0] == counts[1]
    assert MIN_SCANS <= counts[0] <= MAX_SCANS, counts


def test_lookup_scans_are_constant_in_ticket_count(repo: RepoDirs):
    """Looking up every ticket scans the directories a fixed number of times and still finds the
    branch copy, so lookups share the index.
    """
    results = [_scans(repo, n, LOOKUP_SCRIPT) for n in (2, 20)]
    assert results[0][0] == results[1][0]
    assert MIN_SCANS <= results[0][0] <= MAX_SCANS, results
    assert [title for _, title in results] == ["Branch copy", "Branch copy"]


def test_ref_files_with_unparseable_names_are_skipped(repo: RepoDirs):
    """Lookups skip a file on a ticket branch whose name is not a ticket ID, so stray files on
    branches cannot break the board.
    """
    root, worktree = _fixture(repo, 2)
    (worktree / "chitty/tasks/not-a-ticket.md").write_text("Not a ticket.\n")
    git(worktree, "add", ".")
    git(worktree, "commit", "-m", "stray file")
    store = Repo.open(root)
    first = store.lookup(TaskId("TASK", 1))
    second = store.lookup(TaskId("TASK", 2))
    assert first is not None and second is not None
    assert first.task.frontmatter.title == "Ticket 1"
    assert second.task.frontmatter.title == "Branch copy"


def _fixture(repo: RepoDirs, n: int) -> tuple[Path, Path]:
    root = repo.tmp / f"scans-{n}"
    root.mkdir()
    write_ticket_dirs(root)
    for number in range(1, n + 1):
        (root / f"chitty/tasks/TASK-{number}--ticket.md").write_text(
            ticket_text(f"Ticket {number}")
        )
    (root / "chitty/tasks/archive/TASK-1000--old.md").write_text(ticket_text("Old", "done"))
    (root / "chitty/backlog/BACK-1--idea.md").write_text(ticket_text("Idea"))
    git(root, "init", "-b", "main")
    git(root, "add", ".")
    git(root, "commit", "-m", "setup")
    worktree = repo.tmp / f"wt-task-2-{n}"
    git(root, "worktree", "add", "-b", "task-2", str(worktree), "main")
    path = worktree / "chitty/tasks/TASK-2--ticket.md"
    path.write_text(ticket_text("Branch copy"))
    git(worktree, "add", ".")
    git(worktree, "commit", "-m", "branch copy")
    return root, worktree


def _scans(repo: RepoDirs, n: int, script: str) -> tuple[int, str | None]:
    root, _ = _fixture(repo, n)
    environment = os.environ.copy()
    environment["CHITTY_ACTOR"] = "test-agent"
    result = subprocess.run(
        [sys.executable, "-c", script],
        cwd=root,
        env=environment,
        capture_output=True,
        text=True,
        check=True,
    )
    lines = result.stdout.splitlines()
    return int(lines[0]), (lines[1] if len(lines) > 1 else None)


def _root(repo: RepoDirs) -> Path:
    root = repo.tmp / "plain"
    root.mkdir()
    write_ticket_dirs(root)
    (root / "chitty/tasks/TASK-1--one.md").write_text(ticket_text("One"))
    return root


def test_invalid_active_entry_raises_for_any_lookup(repo: RepoDirs):
    """A badly named file in a ticket directory fails every lookup with an error naming the file, so
    the mistake is fixed, not hidden.
    """
    root = _root(repo)
    (root / "chitty/tasks/not-a-ticket.md").write_text("x\n")
    with pytest.raises(ChittyError) as raised:
        Repo.open(root).lookup(TaskId("TASK", 1))
    assert (
        str(raised.value)
        == f"{root / 'chitty/tasks/not-a-ticket.md'}: invalid task ID 'not-a-ticket': "
        "expected PREFIX-N or PREFIX-SUFFIX, e.g. TASK-13"
    )


def test_invalid_archived_entry_raises_for_any_lookup(repo: RepoDirs):
    """A badly named file in an archive directory fails every lookup with an error naming the file,
    so archives are checked too.
    """
    root = _root(repo)
    (root / "chitty/backlog/archive").mkdir()
    (root / "chitty/backlog/archive/not-a-ticket.md").write_text("x\n")
    with pytest.raises(ChittyError) as raised:
        Repo.open(root).lookup(TaskId("TASK", 1))
    assert (
        str(raised.value) == f"{root / 'chitty/backlog/archive/not-a-ticket.md'}: invalid task ID "
        "'not-a-ticket': expected PREFIX-N or PREFIX-SUFFIX, e.g. TASK-13"
    )


def test_duplicate_lists_active_then_archived(repo: RepoDirs):
    """An ID used by two files fails with both paths, active first, so the user can see which copy
    to remove.
    """
    root = _root(repo)
    (root / "chitty/tasks/TASK-3--a.md").write_text(ticket_text("A"))
    (root / "chitty/tasks/archive/TASK-3--b.md").write_text(ticket_text("B"))
    with pytest.raises(ChittyError) as raised:
        Repo.open(root).lookup(TaskId("TASK", 3))
    assert (
        str(raised.value)
        == f"TASK-3 is used by more than one file: {root / 'chitty/tasks/TASK-3--a.md'}, "
        f"{root / 'chitty/tasks/archive/TASK-3--b.md'}"
    )


def test_writes_clear_the_index(repo: RepoDirs, monkeypatch: pytest.MonkeyPatch):
    """Archiving and adding refresh the lookup index, so later lookups on the same `Repo` see the
    change.
    """
    monkeypatch.setenv("CHITTY_ACTOR", "test-agent")
    root = repo.tmp / "invalidate"
    root.mkdir()
    write_ticket_dirs(root)
    (root / "chitty/tasks/TASK-1--one.md").write_text(ticket_text("One", "done"))
    store = Repo.open(root)
    task_id = TaskId("TASK", 1)
    assert store.lookup(task_id) is not None
    store.archive(task_id)
    archived = store.lookup(task_id)
    assert archived is not None
    assert archived.archived
    change = store.add(store.context("tasks"), "New", "Description.", [], {}, date(2026, 11, 23))
    assert store.lookup(change.task.id) is not None


@settings(max_examples=examples(100))
@given(
    st.sets(
        st.tuples(
            st.sampled_from(PROPERTY_IDS),
            st.text(string.ascii_lowercase, min_size=1),
            st.sampled_from(DIRECTORIES),
        )
    )
)
def test_lookup_matches_the_files_on_disk(repo: RepoDirs, drawn):
    """Lookup finds a ticket in any context or archive directory and reports duplicates in a fixed
    order, so the index always matches the disk.
    """
    root = Path(tempfile.mkdtemp(dir=repo.tmp))
    write_ticket_dirs(root)
    paths: dict[TaskId, set[Path]] = {}
    for task_id, slug, directory in drawn:
        name = f"{task_id}--{slug}"
        path = root / "chitty" / directory / f"{name}.md"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(ticket_text(name))
        paths.setdefault(task_id, set()).add(path)
    store = Repo.open(root)
    for task_id in PROPERTY_IDS:
        found = sorted(
            paths.get(task_id, ()),
            key=lambda path: (
                DIRECTORIES.index(str(path.parent.relative_to(root / "chitty"))),
                path.name,
            ),
        )
        if not found:
            assert store.lookup(task_id) is None
        elif len(found) == 1:
            stored = store.lookup(task_id)
            assert stored is not None
            assert stored.task.frontmatter.title == found[0].stem
            expected_context = str(found[0].parent.relative_to(root / "chitty").parts[0])
            assert stored.context == expected_context
        else:
            with pytest.raises(ChittyError) as raised:
                store.lookup(task_id)
            assert str(raised.value) == f"{task_id} is used by more than one file: " + ", ".join(
                str(path) for path in found
            )


def test_source_metadata_is_refreshed_after_git_changes(repo: RepoDirs):
    """After git changes, lookup follows a ticket from `main` to an unmerged branch and back after a
    merge, so `branch` shows where the newest copy is.
    """

    def git(*args):
        return _git(repo.root, *args)

    tasks = repo.root / "chitty" / "tasks"
    tasks.mkdir(parents=True)
    path = tasks / "TASK-1--task.md"
    path.write_text(_task("Baseline", "todo", []))
    git("init", "-b", "main")
    git("add", ".")
    git("-c", "user.name=Test", "-c", "user.email=test@example.com", "commit", "-m", "base")
    store = Repo.open(repo.root)
    task_id = store.resolve("TASK-1")
    baseline = store.lookup(task_id)
    assert baseline is not None
    assert (baseline.task.frontmatter.title, baseline.branch) == ("Baseline", None)

    git("switch", "-c", "task-1")
    path.write_text(_task("Branch title", "todo", []))
    git("add", ".")
    git("-c", "user.name=Test", "-c", "user.email=test@example.com", "commit", "-m", "edit")
    git("switch", "main")
    store._invalidate()
    branch = store.lookup(task_id)
    assert branch is not None
    assert (branch.task.frontmatter.title, branch.branch) == ("Branch title", "task-1")

    git("merge", "--ff-only", "task-1")
    store._invalidate()
    merged = store.lookup(task_id)
    assert merged is not None
    assert (merged.task.frontmatter.title, merged.branch) == ("Branch title", None)


def test_tasks_and_find_see_an_edit_on_the_same_repo(
    repo: RepoDirs, monkeypatch: pytest.MonkeyPatch
):
    """`find` and `tasks` see an edit made through the same `Repo`, so cached reads never return a
    stale status.
    """
    monkeypatch.setenv("CHITTY_ACTOR", "test-agent")
    store = Repo.open(repo.root)
    context = store.context("tasks")
    change = store.add(context, "A task", "Description.", [], {"status": "todo"}, date(2026, 11, 8))
    task_id = change.task.id
    assert store.find(task_id).task.frontmatter.status == "todo"

    store.edit(task_id, Edit(status="doing"))

    assert store.find(task_id).task.frontmatter.status == "doing"
    assert store.tasks(context, "active")[0].task.frontmatter.status == "doing"
