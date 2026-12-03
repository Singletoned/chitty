import shutil
from datetime import date

import pytest
from hypothesis import example, given, settings
from hypothesis import strategies as st

from chitty.check import check
from chitty.model import STATUSES
from chitty.store import Edit, Repo
from tests import examples
from tests.conftest import RepoDirs

MESSAGE = "blocked, but every depends_on ticket is done; move it on or drop the dependencies"


@settings(max_examples=examples(50), deadline=None)
@example("blocked", [("done", False)])
@given(
    st.sampled_from(STATUSES),
    st.lists(st.tuples(st.sampled_from(STATUSES), st.booleans()), max_size=3),
)
def test_warns_only_when_every_dependency_is_done(
    repo: RepoDirs, monkeypatch: pytest.MonkeyPatch, status, dependencies
):
    """A `blocked` ticket warns only when every dependency is done or archived, so tickets aren't
    left waiting on nothing.
    """
    monkeypatch.setenv("CHITTY_ACTOR", "test-agent")
    shutil.rmtree(repo.root / "chitty", ignore_errors=True)
    store = Repo.open(repo.root)
    context = store.context("tasks")
    ids = []
    for index, (dep_status, archived) in enumerate(dependencies):
        stored = store.add(
            context, f"Dependency {index}", "Description.", [], {}, date(2026, 1, 1)
        ).task
        ids.append(str(stored.id))
        path = stored.path
        path.write_text(path.read_text().replace("status: todo", f"status: {dep_status}"))
        if archived:
            context.archive_directory.mkdir(parents=True, exist_ok=True)
            path.rename(context.archive_directory / path.name)
    stored = store.add(
        context, "Waiting", "Description.", [], {"depends_on": ids}, date(2026, 1, 1)
    ).task
    if status == "blocked":
        store.edit(stored.id, Edit(status="blocked", note="Waiting for dependencies."))
    else:
        stored.path.write_text(stored.path.read_text().replace("status: todo", f"status: {status}"))
    warnings = [
        p
        for p in check(store, store.contexts(), [])
        if p.path == stored.path and p.severity == "warning" and p.message == MESSAGE
    ]
    assert len(warnings) == int(
        status == "blocked"
        and bool(dependencies)
        and all(s == "done" or archived for s, archived in dependencies)
    )


def test_unresolved_unparseable_and_duplicate_dependencies_do_not_warn(
    repo: RepoDirs, monkeypatch: pytest.MonkeyPatch
):
    """A missing, unreadable or duplicated dependency never counts as done, so a broken reference
    can't trigger a wrong "move it on".
    """
    monkeypatch.setenv("CHITTY_ACTOR", "test-agent")
    store = Repo.open(repo.root)
    context = store.context("tasks")
    dependency = store.add(context, "Dependency", "Description.", [], {}, date(2026, 1, 1)).task
    dependency.path.write_text(dependency.path.read_text().replace("status: todo", "status: done"))
    waiting = store.add(
        context,
        "Waiting",
        "Description.",
        [],
        {"depends_on": [str(dependency.id)]},
        date(2026, 1, 1),
    ).task
    store.edit(waiting.id, Edit(status="blocked", note="Waiting."))

    def warns():
        return any(
            p.path == waiting.path and p.message == MESSAGE
            for p in check(store, store.contexts(), [])
        )

    assert warns()
    original = dependency.path.read_text()
    dependency.path.write_text("not a ticket")
    assert not warns()
    dependency.path.write_text(original)
    duplicate = dependency.path.with_name(f"{dependency.id}--duplicate.md")
    duplicate.write_text(original)
    assert not warns()
    duplicate.unlink()
    dependency.path.unlink()
    assert not warns()


def test_dependency_in_another_context_is_resolved_for_path_filter(
    repo: RepoDirs, monkeypatch: pytest.MonkeyPatch
):
    """A path-filtered `check` still resolves dependencies in other contexts and archives, so
    filtering doesn't hide the warning.
    """
    monkeypatch.setenv("CHITTY_ACTOR", "test-agent")
    store = Repo.open(repo.root)
    other = store.context("human")
    dependency = store.add(other, "Other", "Description.", [], {}, date(2026, 1, 1)).task
    other.archive_directory.mkdir(parents=True, exist_ok=True)
    dependency.path.rename(other.archive_directory / dependency.path.name)
    waiting = store.add(
        store.context("tasks"),
        "Waiting",
        "Description.",
        [],
        {"depends_on": [str(dependency.id)]},
        date(2026, 1, 1),
    ).task
    store.edit(waiting.id, Edit(status="blocked", note="Waiting."))
    assert any(
        p.path == waiting.path and p.message == MESSAGE
        for p in check(store, [store.context("tasks")], [waiting.path])
    )
