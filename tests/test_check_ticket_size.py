import shutil
from datetime import date

import pytest
from hypothesis import example, given, settings
from hypothesis import strategies as st

import chitty.check as check_module
from chitty.check import check, errors
from chitty.model import SECTION_ORDER, STATUSES, parse
from chitty.store import Repo
from tests import examples
from tests.conftest import RepoDirs


@settings(max_examples=examples(100))
@given(
    entries=st.lists(
        st.one_of(
            st.tuples(st.just("transition"), st.sampled_from(["cold-read", "planning", "todo"])),
            st.tuples(
                st.just("event"),
                st.sampled_from(
                    [
                        "cold read",
                        "replaced notes; cold read",
                        "changed title",
                        "changed title, description",
                        "changed description, notes",
                        "replaced notes",
                        "replaced notes; changed title, labels",
                    ]
                ),
            ),
        )
    )
)
def test_cold_reads_since_retitle(entries):
    """Cold reads are counted only since the last title change, so a rewritten ticket starts with a
    fresh allowance.
    """
    lines = []
    expected = 0
    for kind, value in entries:
        if kind == "transition":
            lines.append(f"- 2026-01-01T00:00:00Z a planning → {value}")
        else:
            lines.append(f"- 2026-01-01T00:00:00Z a: {value}")
            expected += sum(action == "cold read" for action in value.split("; "))
            if value in {
                "changed title",
                "changed title, description",
                "replaced notes; changed title, labels",
            }:
                expected = 0
    assert check_module.cold_reads_since_retitle("\n".join(lines)) == expected


def test_retitle_resets_warning(repo: RepoDirs, monkeypatch: pytest.MonkeyPatch):
    """A retitle clears the too-many-cold-reads warning in `check`, so a rewritten ticket isn't
    flagged for its old drafts.
    """
    monkeypatch.setenv("CHITTY_ACTOR", "test-agent")
    store = Repo.open(repo.root)
    context = store.context("tasks")
    path = store.add(
        context, "Ticket", "description", [], {"status": "planning"}, date(2026, 1, 1)
    ).task.path
    task = parse(path.read_text())
    transition = "- 2026-01-01T00:00:00Z a: cold read"
    event = "- 2026-01-01T00:00:00Z a: changed title, description"
    for retitled in (False, True):
        lines = [transition] * 3 + ([event] if retitled else []) + [transition]
        path.write_text(task.with_section("History", "\n".join(lines)).render())
        warnings = [
            p
            for p in check(store, store.contexts(), [])
            if p.path == path and "cold reads;" in p.message
        ]
        assert bool(warnings) == (not retitled)


@settings(max_examples=examples(100), deadline=None)
@given(
    status=st.sampled_from(STATUSES),
    description_size=st.sampled_from([1, 9900, 10000, 20000, 21000]),
    notes_size=st.sampled_from([0, 9900, 10000, 20000, 21000]),
    character=st.sampled_from(["a", "é"]),
)
@example(status="todo", description_size=10000, notes_size=10000, character="a")
def test_file_size_warning(
    repo: RepoDirs, monkeypatch: pytest.MonkeyPatch, status, description_size, notes_size, character
):
    """A ticket still being planned warns above 20000 bytes and names its largest section, so
    oversized tickets get trimmed before work.
    """
    monkeypatch.setenv("CHITTY_ACTOR", "test-agent")
    for directory in (repo.root / "chitty").glob("*"):
        if directory.is_dir():
            shutil.rmtree(directory)
        else:
            directory.unlink()
    store = Repo.open(repo.root)
    context = store.context("tasks")
    path = store.add(
        context,
        "Ticket",
        character * description_size,
        [],
        {"status": "review" if status in {"done", "dropped"} else status},
        date(2026, 1, 1),
    ).task.path
    task = parse(path.read_text()).with_field("status", status)
    if notes_size:
        task = task.with_section("Notes", character * notes_size)
    path.write_text(task.render())
    task = parse(path.read_text())
    sizes = {name: len((task.section(name) or "").encode("utf-8")) for name in SECTION_ORDER}
    largest = max(SECTION_ORDER, key=sizes.__getitem__)
    size = path.stat().st_size
    warnings = [
        p
        for p in check(store, store.contexts(), [])
        if p.path == path and "ticket file is" in p.message
    ]
    expected = (
        status in {"to-plan", "planning", "cold-read", "to-approve", "todo"} and size > 20_000
    )
    assert len(warnings) == int(expected)
    if expected:
        assert warnings[0].severity == "warning"
        assert warnings[0].message == (
            f"ticket file is {size} bytes; trim it below 20000 "
            f"(largest section: {largest}, {sizes[largest]} bytes)"
        )


@settings(max_examples=examples(100), deadline=None)
@given(
    status=st.sampled_from(STATUSES),
    description_words=st.sampled_from([1, 2, 250, 499, 500, 501]),
    criterion_words=st.sampled_from([0, 1, 2, 250, 500, 501]),
    notes_words=st.sampled_from([0, 1, 199, 200, 201]),
    history=st.lists(st.sampled_from(["cold-read", "planning", "todo"]), max_size=5),
    archived=st.booleans(),
)
def test_limits(
    repo: RepoDirs,
    monkeypatch: pytest.MonkeyPatch,
    status,
    description_words,
    criterion_words,
    notes_words,
    history,
    archived,
):
    """Planning-stage tickets warn once each for long specs, long notes and repeated cold reads,
    never as errors, so authors simplify or split them.
    """
    monkeypatch.setenv("CHITTY_ACTOR", "test-agent")
    for directory in (repo.root / "chitty").glob("*"):
        if directory.is_dir():
            shutil.rmtree(directory)
        else:
            directory.unlink()
    store = Repo.open(repo.root)
    context = store.context("tasks")
    criteria = ["word " * criterion_words] if criterion_words else []
    path = store.add(
        context,
        "Ticket",
        "word " * description_words,
        criteria,
        {"status": "review" if status in {"done", "dropped"} else status},
        date(2026, 1, 1),
    ).task.path
    task = parse(path.read_text())
    if status in {"done", "dropped"}:
        task = task.with_field("status", status)
    if notes_words:
        task = task.with_section("Notes", "word " * notes_words)
    history_text = "\n".join(
        f"- 2026-01-01T00:00:00Z a: {'cold read' if new == 'cold-read' else 'replaced notes'}"
        for new in history
    )
    task = task.with_section("History", history_text)
    path.write_text(task.render())
    if archived:
        target = context.archive_directory / path.name
        target.parent.mkdir(parents=True, exist_ok=True)
        path.rename(target)
        path = target

    problems = check(store, store.contexts(), [])
    warnings = [problem for problem in problems if problem.path == path]
    spec = [p for p in warnings if "specification has" in p.message]
    notes = [p for p in warnings if "notes have" in p.message]
    reads = [p for p in warnings if "cold reads;" in p.message]
    assert bool(spec) == (
        status in {"to-plan", "planning", "cold-read", "to-approve", "todo"}
        and description_words + criterion_words > 500
    )
    assert bool(notes) == (status in {"to-approve", "todo"} and notes_words > 200)
    assert bool(reads) == (
        status in {"to-plan", "planning", "cold-read", "to-approve", "todo"}
        and history.count("cold-read") > 2
    )
    for group in (spec, notes, reads):
        assert len(group) <= 1
        assert all(p.severity == "warning" for p in group)
        assert errors(group) == []
    if spec:
        assert "simplify or split" in spec[0].message
    if notes:
        assert "--set-notes ''" in notes[0].message
    if reads:
        assert "simplify or split" in reads[0].message
