import os
import re
import subprocess
from dataclasses import dataclass
from datetime import date
from pathlib import Path

import pytest
from hypothesis import HealthCheck, given, settings
from hypothesis import strategies as st

from chitty.errors import ChittyError
from chitty.ids import TaskId
from chitty.store import GUIDE_BEGIN, GUIDE_END, Context, Edit, Repo, managed_block
from tests.conftest import RepoDirs
from tests.support import ticket_file

TODAY = date(2026, 10, 23)


@dataclass
class Store:
    """A `repo` fixture opened as a `Repo`, with its tasks context and `CHITTY_ACTOR` set."""

    tmp: Path
    root: Path
    repo: Repo
    tasks: Context

    def add(self, title, context=None, **fields):
        context = context or self.tasks
        fields.setdefault("status", "todo")
        return self.repo.add(context, title, "Describe.", [], fields, TODAY).task


def open_store(dirs: RepoDirs, monkeypatch: pytest.MonkeyPatch) -> Store:
    monkeypatch.setenv("CHITTY_ACTOR", "test-agent")
    repo = Repo.open(dirs.root)
    return Store(dirs.tmp, dirs.root, repo, repo.context("tasks"))


@pytest.fixture
def store(repo: RepoDirs, monkeypatch: pytest.MonkeyPatch) -> Store:
    return open_store(repo, monkeypatch)


def run_git(root: Path, *args: str) -> None:
    subprocess.run(["git", *args], cwd=root, check=True, capture_output=True)


def remove_worktree(root: Path, path: Path) -> None:
    if path.exists():
        run_git(root, "worktree", "remove", "--force", str(path))


def commit(root: Path, message: str, timestamp: str, cwd: Path | None = None) -> None:
    cwd = cwd or root
    environment = {
        **os.environ,
        "GIT_AUTHOR_DATE": timestamp,
        "GIT_COMMITTER_DATE": timestamp,
    }
    subprocess.run(["git", "add", "--all"], cwd=cwd, check=True, env=environment)
    subprocess.run(
        ["git", "commit", "--quiet", "-m", message],
        cwd=cwd,
        check=True,
        env=environment,
    )


def test_managed_block_reads_marked_and_legacy_files(store: Store):
    """`managed_block` finds the marked guide block and the older `## Chitty` section,
    so upgrades replace guides written by either version.
    """
    marked = f"Before\n{GUIDE_BEGIN}\ncontent\n{GUIDE_END}\nAfter\n"
    assert managed_block(marked) == f"{GUIDE_BEGIN}\ncontent\n{GUIDE_END}\n"
    legacy = "Before\n## Chitty\nlegacy\n## Other\nAfter\n"
    assert managed_block(legacy) == "## Chitty\nlegacy\n"
    assert managed_block("Before\n## Other\n") is None


def test_missing_directory_is_empty(store: Store):
    """A context whose directory does not exist lists no tickets and is not created by reading."""
    assert store.repo.tasks(store.tasks, "all") == []
    assert not store.tasks.directory.exists()


def test_add_numbers_sequentially_and_names_files(store: Store):
    """New tickets get the next number, a slug file name (bare ID when the title has no
    ASCII) and a first history line.
    """
    first = store.add("Add search!")
    second = store.add("日本語")
    assert first.id == TaskId("TASK", 1)
    assert first.path == store.root / "chitty/tasks/TASK-1--add-search.md"
    assert second.path.name == "TASK-2.md"
    assert [t.id.number for t in store.repo.tasks(store.tasks, "active")] == [1, 2]
    assert re.search(
        r"^- \d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z test-agent → todo$",
        first.task.section("History") or "",
    )


def test_delete_mode_requires_git_history_for_new_ids(store: Store):
    """Delete-mode archiving refuses new IDs without Git history, since deleted tickets
    would otherwise let numbers be reused.
    """
    config = store.root / "chitty.toml"
    config.write_text(
        config.read_text().replace("[contexts.tasks]", 'archive = "delete"\n\n[contexts.tasks]')
    )
    repo = Repo.open(store.root)

    with pytest.raises(ChittyError, match="git history is unavailable"):
        repo.add(repo.context("tasks"), "One", "Describe.", [], {}, TODAY)


def test_numbers_count_archived_tasks(store: Store):
    """Archived tickets still count when numbering, so an ID is never reused."""
    store.add("One")
    store.repo.archive(TaskId("TASK", 1))
    assert store.add("Two").id.number == 2


def test_sequential_numbers_refuse_non_main_git_checkouts(store: Store):
    """Sequential numbers are allocated only on `main`, so two branches cannot take the same ID."""
    run_git(store.root, "init", "--quiet", "-b", "main")
    run_git(store.root, "config", "user.email", "test@example.com")
    run_git(store.root, "config", "user.name", "Test")
    run_git(store.root, "add", "chitty.toml")
    run_git(store.root, "commit", "--quiet", "-m", "setup")
    run_git(store.root, "switch", "--quiet", "-c", "feature")
    with pytest.raises(ChittyError, match="only be allocated on main"):
        store.repo.next_number(store.tasks)


def test_sequential_numbers_work_outside_git(store: Store):
    """Sequential numbering works in a directory that is not a Git repository."""
    assert store.repo.next_number(store.tasks) == 1


def test_numbers_ignore_committed_tasks_on_another_branch(
    store: Store, request: pytest.FixtureRequest
):
    """Numbering on `main` ignores tickets committed only on other branches."""
    run_git(store.root, "init", "--quiet")
    run_git(store.root, "config", "user.email", "test@example.com")
    run_git(store.root, "config", "user.name", "Test")
    run_git(store.root, "branch", "-M", "main")
    commit(store.root, "initial setup", "2026-10-23T00:00:00+00:00")

    worktree = store.tmp / "other-branch"
    run_git(store.root, "worktree", "add", "--quiet", "-b", "other", str(worktree))
    request.addfinalizer(lambda: remove_worktree(store.root, worktree))
    branch_tasks = worktree / "chitty/tasks"
    (branch_tasks / "archive").mkdir(parents=True, exist_ok=True)
    ticket = "---\ntitle: {}\nstatus: {}\ncreated: 2026-10-23\n---\n\n## Description\n\nDescribe.\n"
    (branch_tasks / "archive/TASK-1--archived-branch-task.md").write_text(
        ticket.format("Archived branch task", "done")
    )
    (branch_tasks / "TASK-2--active-branch-task.md").write_text(
        ticket.format("Active branch task", "todo")
    )
    commit(store.root, "branch tasks", "2026-10-23T00:00:01+00:00", cwd=worktree)
    run_git(store.root, "worktree", "remove", "--force", str(worktree))

    main_repo = Repo.open(store.root)
    task = main_repo.add(
        main_repo.context("tasks"), "Main branch task", "Describe.", [], {}, TODAY
    ).task
    assert task.id.number == 1


def test_add_checks_dependencies(store: Store):
    """`add` refuses a dependency on a ticket that does not exist, so links never dangle."""
    ticket_file(store.root, "human", "HUMAN-1", title="Password")
    with pytest.raises(ChittyError, match="no task TASK-999"):
        store.add("Blocked", depends_on=["TASK-999"])
    assert store.add("Blocked", depends_on=["HUMAN-1"]).task.frontmatter.depends_on == ["HUMAN-1"]


def test_reads_newer_task_state_from_another_branch_at_the_same_second(
    store: Store, request: pytest.FixtureRequest
):
    """Reads take a ticket's newer copy from its branch even when commits share a timestamp,
    so a claimed ticket shows as `doing` from `main` and the worktree.
    """
    run_git(store.root, "init", "--quiet")
    run_git(store.root, "config", "user.email", "test@example.com")
    run_git(store.root, "config", "user.name", "Test")
    run_git(store.root, "branch", "-M", "main")
    stored = store.add("One")
    timestamp = "2026-10-23T00:00:00+00:00"
    commit(store.root, "main task", timestamp)
    worktree = store.tmp / "task-1"
    run_git(store.root, "worktree", "add", "--quiet", "-b", "task-1", str(worktree))
    request.addfinalizer(
        lambda: run_git(store.root, "worktree", "remove", "--force", str(worktree))
    )
    path = worktree / stored.path.relative_to(store.root)
    path.write_text(path.read_text().replace("status: todo", "status: doing"))
    commit(store.root, "claim task", timestamp, cwd=worktree)

    task = Repo.open(store.root).find(stored.id)
    assert task.task.frontmatter.status == "doing"
    assert task.branch == "task-1"

    task = Repo.open(worktree).find(stored.id)
    assert task.task.frontmatter.status == "doing"
    assert task.path == path


def test_find_and_resolve(store: Store):
    """`find` resolves a bare number and fails clearly for an unknown ticket or prefix."""
    store.add("One")
    assert store.repo.find(store.repo.resolve("1")).task.frontmatter.title == "One"
    with pytest.raises(ChittyError, match="no task TASK-9"):
        store.repo.find(TaskId("TASK", 9))
    with pytest.raises(ChittyError, match="prefix 'NOPE'"):
        store.repo.find(TaskId("NOPE", 1))


def test_description_replacement_records_history(store: Store):
    """Replacing text in a description adds a history line, so the change is traceable."""
    stored = store.add("One")
    changed = store.repo.edit(stored.id, Edit(replace_in_description=[("Describe", "Explain")]))
    assert "test-agent: changed description" in (changed.task.task.section("History") or "")


def test_save_skips_unchanged(store: Store):
    """An edit that changes nothing leaves the file untouched, and an empty edit is refused,
    so no-op commands make no noise.
    """
    stored = store.add("One")
    mtime = stored.path.stat().st_mtime_ns
    change = store.repo.edit(stored.id, Edit(status="todo"))
    assert change.paths == ()
    assert stored.path.stat().st_mtime_ns == mtime
    change = store.repo.edit(stored.id, Edit(status="doing"))
    assert change.paths == (stored.path,)
    timestamp = rf"{date.today().isoformat()}T\d{{2}}:\d{{2}}:\d{{2}}Z"
    assert re.search(
        rf"^- {timestamp} test-agent → todo\n- {timestamp} test-agent todo → doing$",
        change.task.task.section("History") or "",
    )
    with pytest.raises(ChittyError, match="nothing to change"):
        store.repo.edit(stored.id, Edit(add_labels=[]))


def test_review_must_be_independent_and_can_be_explicitly_overridden(store: Store):
    """An actor who planned or moved a ticket to review cannot pass it unless they override,
    and the override is recorded.
    """
    stored = store.add("One")
    store.repo.edit(stored.id, Edit(plan="Implement it."))
    store.repo.edit(stored.id, Edit(status="review"))

    with pytest.raises(
        ChittyError,
        match="test-agent cannot review this task: wrote the plan, moved the task to review;",
    ) as refusal:
        store.repo.edit(
            stored.id,
            Edit(status="done", note="Reviewed: looks good\n1: pass - looks good"),
        )
    message = str(refusal.value)
    for phrase in ("subagent", "self-check", "different session"):
        assert phrase in message
    assert "leave the review to another agent" not in message

    completed = store.repo.edit(
        stored.id,
        Edit(
            status="done",
            note="Reviewed: emergency approval\n1: pass - looks good",
            override_review_independence=True,
        ),
    ).task
    assert "test-agent: changed notes; overrode review independence\n" in (
        completed.task.section("History") or ""
    )


def test_combined_edit_history_still_marks_review_involvement(
    store: Store, monkeypatch: pytest.MonkeyPatch
):
    """A combined edit still records ticking criteria, so it blocks that actor from reviewing."""
    stored = store.add("One")
    store.repo.edit(stored.id, Edit(add_criteria=["Works"]))
    store.repo.edit(stored.id, Edit(plan="Implement it.", check=[1], note="Done."))
    monkeypatch.setenv("CHITTY_ACTOR", "worker")
    store.repo.edit(stored.id, Edit(status="review"))
    monkeypatch.setenv("CHITTY_ACTOR", "test-agent")

    with pytest.raises(
        ChittyError,
        match="test-agent cannot review this task: wrote the plan, ticked acceptance criteria;",
    ):
        store.repo.edit(
            stored.id,
            Edit(status="done", note="Reviewed: looks good\n1: pass - looks good"),
        )


def test_tick_made_during_review_does_not_block_the_reviewers_verdict(
    store: Store, monkeypatch: pytest.MonkeyPatch
):
    """A reviewer who ticks criteria during review can still give the verdict."""
    stored = store.add("One")
    store.repo.edit(stored.id, Edit(add_criteria=["Works"]))
    monkeypatch.setenv("CHITTY_ACTOR", "author")
    store.repo.edit(stored.id, Edit(status="review"))
    monkeypatch.setenv("CHITTY_ACTOR", "reviewer")
    store.repo.edit(stored.id, Edit(check=[1]))

    changed = store.repo.edit(stored.id, Edit(status="doing", note="Review\n1: fail - bad"))
    assert changed.task.task.frontmatter.status == "doing"


def test_tick_made_during_doing_still_blocks_the_reviewer(
    store: Store, monkeypatch: pytest.MonkeyPatch
):
    """Ticking criteria while the ticket is `doing` counts as work, so it blocks that reviewer."""
    stored = store.add("One")
    store.repo.edit(stored.id, Edit(add_criteria=["Works"]))
    store.repo.edit(stored.id, Edit(status="doing"))
    monkeypatch.setenv("CHITTY_ACTOR", "reviewer")
    store.repo.edit(stored.id, Edit(check=[1]))
    monkeypatch.setenv("CHITTY_ACTOR", "author")
    store.repo.edit(stored.id, Edit(status="review"))
    monkeypatch.setenv("CHITTY_ACTOR", "reviewer")

    with pytest.raises(ChittyError, match="ticked acceptance criteria"):
        store.repo.edit(
            stored.id,
            Edit(status="done", note="Reviewed: looks good\n1: pass - looks good"),
        )


def test_plan_written_during_review_still_blocks_the_reviewer(
    store: Store, monkeypatch: pytest.MonkeyPatch
):
    """Writing the plan during review blocks the reviewer, since they would then pass their
    own plan.
    """
    stored = store.add("One")
    store.repo.edit(stored.id, Edit(add_criteria=["Works"]))
    monkeypatch.setenv("CHITTY_ACTOR", "author")
    store.repo.edit(stored.id, Edit(status="review"))
    monkeypatch.setenv("CHITTY_ACTOR", "reviewer")
    store.repo.edit(stored.id, Edit(plan="Second thoughts."))

    with pytest.raises(ChittyError, match="wrote the plan"):
        store.repo.edit(
            stored.id,
            Edit(status="done", note="Reviewed: looks good\n1: pass - looks good"),
        )


def test_review_criteria_are_immutable_through_repo_edit(store: Store):
    """Acceptance criteria cannot be added or removed in review, so the reviewer judges the
    agreed criteria.
    """
    stored = store.add("One")
    store.repo.edit(stored.id, Edit(status="review"))
    original = stored.path.read_text()
    for mutation, message in (
        (Edit(add_criteria=["New"]), "--ac is not allowed"),
        (Edit(rm_criteria=[1]), "--rm-ac is not allowed"),
    ):
        with pytest.raises(ChittyError, match=message):
            store.repo.edit(stored.id, mutation)
        assert stored.path.read_text() == original


def test_edit_that_changes_nothing_records_no_history(store: Store):
    """Setting a field to its current value writes nothing and adds no history."""
    stored = store.add("One", priority="high")
    before = stored.path.read_text()

    change = store.repo.edit(stored.id, Edit(priority="high"))

    assert change.paths == ()
    assert stored.path.read_text() == before


@settings(suppress_health_check=[HealthCheck.function_scoped_fixture])
@given(
    count=st.integers(min_value=1, max_value=5),
    data=st.data(),
    near_misses=st.lists(
        st.sampled_from(["- 1. pass", "  2 pass", "* 3: pass", "4. pass"]), max_size=5
    ),
)
def test_verdict_error_reports_numbers_and_near_misses(
    store: Store,
    monkeypatch: pytest.MonkeyPatch,
    count: int,
    data,
    near_misses: list[str],
):
    numbers = data.draw(
        st.one_of(
            st.permutations(list(range(1, count + 1))),
            st.lists(st.integers(min_value=0, max_value=8), max_size=10),
        )
    )
    monkeypatch.setenv("CHITTY_ACTOR", "author")
    stored = store.add("Verdict diagnostics")
    store.repo.edit(stored.id, Edit(add_criteria=[f"Criterion {i}" for i in range(count)]))
    store.repo.edit(stored.id, Edit(status="review"))
    monkeypatch.setenv("CHITTY_ACTOR", "reviewer")
    note = "\n".join(
        ["Reviewed: evidence", "123abc", "Ran 3 tests"]
        + [f"{n}: pass - evidence" for n in numbers]
        + near_misses
    )
    expected = set(range(1, count + 1))
    problems = {
        "missing": sorted(expected - set(numbers)),
        "duplicated": sorted(n for n in set(numbers) if numbers.count(n) > 1),
        "out-of-range": sorted(set(numbers) - expected),
    }
    if any(problems.values()):
        with pytest.raises(ChittyError) as error:
            store.repo.edit(stored.id, Edit(status="done", note=note))
        message = str(error.value)
        for label, values in problems.items():
            if values:
                assert f"{label} {', '.join(map(str, values))}" in message
            else:
                assert label not in message
        for line in near_misses:
            assert repr(line) in message
        assert "123abc" not in message
        assert "Ran 3 tests" not in message
        assert "1: pass -" in message
        assert "^(" not in message
    else:
        changed = store.repo.edit(stored.id, Edit(status="done", note=note))
        assert changed.task.task.frontmatter.status == "done"


def test_review_completion_requires_a_review_note(store: Store, monkeypatch: pytest.MonkeyPatch):
    """Passing review needs a note starting `Reviewed:`, so every verdict has its evidence."""
    stored = store.add("One")
    store.repo.edit(stored.id, Edit(status="review"))
    monkeypatch.setenv("CHITTY_ACTOR", "reviewer")

    with pytest.raises(ChittyError, match="requires --note starting 'Reviewed:'"):
        store.repo.edit(stored.id, Edit(status="done"))

    store.repo.edit(
        stored.id,
        Edit(status="done", note="Reviewed: looks good\n1: pass - looks good"),
    )


def test_status_change_adds_history_to_an_existing_task(store: Store):
    """A status change adds a history line even when the ticket's history is empty."""
    stored = store.add("One")
    stored.path.write_text(stored.task.with_section("History", "").render())

    changed = store.repo.edit(stored.id, Edit(status="doing")).task

    assert re.search(
        rf"^- {date.today().isoformat()}T\d{{2}}:\d{{2}}:\d{{2}}Z test-agent todo → doing$",
        changed.task.section("History") or "",
    )


def test_archive_and_restore(store: Store):
    """Archiving moves a ticket to `archive/` with history, refuses a second archive, and
    restore puts it back.
    """
    stored = store.add("One")
    archived = store.repo.archive(stored.id).task
    assert archived.path == store.root / "chitty/tasks/archive/TASK-1--one.md"
    assert store.repo.tasks(store.tasks, "active") == []
    assert len(store.repo.tasks(store.tasks, "archived")) == 1
    timestamp = rf"{date.today().isoformat()}T\d{{2}}:\d{{2}}:\d{{2}}Z"
    assert re.search(
        rf"^- {timestamp} test-agent → todo\n- {timestamp} test-agent todo → archived$",
        archived.task.section("History") or "",
    )
    with pytest.raises(ChittyError, match="already archived"):
        store.repo.archive(stored.id)
    restored = store.repo.restore(stored.id).task
    assert restored.path == stored.path
    assert "archived → todo" in (restored.task.section("History") or "")


def test_unexpected_files_are_errors(store: Store):
    """An unknown file in a ticket directory is an error naming it, not silently ignored."""
    store.add("One")
    (store.tasks.directory / "notes.txt").write_text("hi")
    with pytest.raises(ChittyError, match="notes.txt"):
        store.repo.tasks(store.tasks, "active")


def test_another_prefix_is_allowed_in_a_context_directory(store: Store):
    """A ticket with another context's prefix is read from a context directory, not refused."""
    store.tasks.directory.mkdir(parents=True)
    path = store.tasks.directory / "HUMAN-1--person-needed.md"
    path.write_text(
        "---\ntitle: Person needed\nstatus: todo\ncreated: 2026-11-11\n---\n"
        "\n## Description\n\nHelp\n"
    )
    tasks = store.repo.tasks(store.tasks, "active")
    assert [str(task.id) for task in tasks] == ["HUMAN-1"]


def test_malformed_file_error_names_path(store: Store):
    """A malformed ticket's error names its file, so it is easy to fix."""
    stored = store.add("One")
    stored.path.write_text("nope\n")
    with pytest.raises(ChittyError, match="TASK-1--one.md: file must start"):
        store.repo.find(stored.id)
