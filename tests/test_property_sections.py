from datetime import UTC, date, datetime, timedelta

import pytest
from hypothesis import example, given
from hypothesis import strategies as st

from chitty.model import (
    ACCEPTANCE_CRITERIA,
    DESCRIPTION,
    NOTES,
    PLAN,
    SUMMARY,
    SectionName,
    Task,
    TaskError,
    _text_lines,
    new_task,
    parse,
)

SECTIONS = (DESCRIPTION, ACCEPTANCE_CRITERIA, PLAN, NOTES, SUMMARY)
TEXT_CHARS = st.sampled_from("abc :-*`~|")
SPLIT_CHARS = st.sampled_from(["\x0c", "\x1c", "\x1d", "\x1e", "\x85", "\u2028"])
LINE = st.one_of(
    st.text(alphabet=TEXT_CHARS, max_size=8),
    st.builds(lambda pre, text: pre + text, SPLIT_CHARS, st.just("## Plan")),
    st.sampled_from(
        [
            "## Plan",
            "## Notes",
            "## Summary",
            "## Description",
            "##\tPlan",
            "## Notes\t",
            "### Plan",
            "### Notes",
            "```",
            "~~~",
            "````",
            "  ```",
            "```python",
        ]
    ),
)
BODY = st.lists(LINE, max_size=8).map("\n".join)
NOTE_ACTOR = st.text(alphabet="abcdefghijklmnopqrstuvwxyz0123456789-", min_size=1, max_size=12)
NOTE_LINE = st.one_of(
    st.text(alphabet="abcXYZ0123 é:-*`~|", min_size=1, max_size=30).filter(
        lambda text: bool(text.strip()) and bool(text.strip(" -"))
    ),
    st.sampled_from(["```", "~~~", "  ```", "   ~~~", "```python", "    ```"]),
)
NOTE_TEXT = st.lists(NOTE_LINE, min_size=1, max_size=4).map("\n".join)
REFERENCE_LINE = st.builds(
    lambda indent, actor: f"{' ' * indent}### 2026-11-01T14:32:05Z {actor}",
    st.integers(min_value=0, max_value=3),
    NOTE_ACTOR,
)
EMBEDDED_REFERENCE = st.builds(
    lambda before, heading, after: f"{before}\n{heading}\n{after}",
    NOTE_LINE,
    REFERENCE_LINE,
    NOTE_LINE,
)


def base_task() -> Task:
    task = new_task("Property", date(2026, 1, 1), "Base description.", ["criterion"], {})
    task = task.with_section(PLAN, "Base plan.")
    task = task.with_note("Base notes.")
    return task.with_section(SUMMARY, "Base summary.")


def snapshot(task: Task, skip: str) -> dict[str, object]:
    sections: dict[str, object] = {name: task.section(name) for name in SECTIONS if name != skip}
    if skip != ACCEPTANCE_CRITERIA:
        sections[ACCEPTANCE_CRITERIA] = tuple(
            (criterion.checked, criterion.text) for criterion in task.criteria
        )
    return sections


@given(
    st.lists(
        st.tuples(
            st.integers(min_value=0, max_value=2),
            st.one_of(st.sampled_from(("alice", "bob")), NOTE_ACTOR),
            st.lists(st.one_of(NOTE_TEXT, EMBEDDED_REFERENCE), min_size=1, max_size=3),
        ),
        max_size=20,
    )
)
@example(writes=[(0, "alice", ["0 "])])
@example(writes=[(0, "alice", [" ```"])])
def test_stamped_writes(writes):
    """Stamped notes join a repeated last reference, refuse an earlier one or embedded headings,
    and keep each entry's text, so every note reference names exactly one entry.
    """
    task = base_task()
    base = datetime(2026, 1, 1, tzinfo=UTC)
    seconds = 0
    refs = []
    entries = {}
    for advance, actor, texts in writes:
        seconds += advance
        when = base + timedelta(seconds=seconds, microseconds=500)
        ref = f"{when.strftime('%Y-%m-%dT%H:%M:%SZ')} {actor}"
        before = task.render()
        invalid = any("### 2026-11-01T14:32:05Z " in text for text in texts)
        if invalid or (ref in refs and ref != refs[-1]):
            with pytest.raises(TaskError):
                task.with_stamped_note(texts, when, actor)
            assert task.render() == before
            continue
        try:
            task = task.with_stamped_note(texts, when, actor)
        except TaskError:
            assert any("```" in text or "~~~" in text for text in texts)
            assert task.render() == before
            continue
        if not refs or ref != refs[-1]:
            refs.append(ref)
            entries[ref] = []
        # Writes strip trailing spaces from each line.
        entries[ref].extend("\n".join(line.rstrip() for line in text.split("\n")) for text in texts)
        task = parse(task.render())
        assert task.note_references() == refs
        assert len(refs) == len(set(refs))
        notes = task.section(NOTES) or ""
        for reference, accepted in entries.items():
            body = notes.split(f"### {reference}\n\n", 1)[1].split("\n\n### ", 1)[0]
            assert body == "\n\n".join(accepted)


@given(
    st.lists(st.integers(min_value=0, max_value=7), unique=True),
    st.lists(st.tuples(NOTE_ACTOR, st.one_of(NOTE_TEXT, st.just("### Plan\nbody"))), max_size=8),
)
@example(removals=[], writes=[("0", " ```")])
def test_without_note(removals, writes):
    """Removing a note by reference drops only that entry and refuses unknown ones, so deleting
    a note never damages its neighbours.
    """
    task = base_task()
    base = datetime(2026, 1, 1, tzinfo=UTC)
    for i, (actor, text) in enumerate(writes):
        before = task.render()
        try:
            task = task.with_stamped_note([text], base + timedelta(seconds=i), actor)
        except TaskError:
            assert "```" in text or "~~~" in text
            assert task.render() == before
    refs = task.note_references()
    original = task.section(NOTES) or ""
    entries = {
        ref: original.split("### " + ref, 1)[1].split("\n\n### 2026-01-01T", 1)[0].rstrip("\n")
        for ref in refs
    }
    remove = [refs[index] for index in removals if index < len(refs)]
    for ref in remove:
        task = task.without_note(ref)
    kept = [ref for ref in refs if ref not in remove]
    assert task.note_references() == kept
    notes = task.section(NOTES) or ""
    for ref in kept:
        assert (
            notes.split("### " + ref, 1)[1].split("\n\n### 2026-01-01T", 1)[0].rstrip("\n")
            == entries[ref]
        )
    before = task.render()
    with pytest.raises(TaskError):
        task.without_note("unknown")
    assert task.render() == before


def test_without_note_keeps_fenced_neighbour():
    base = datetime(2026, 1, 1, tzinfo=UTC)
    fenced = "```\nabc\n```"
    task = base_task().with_stamped_note([fenced], base, "alice")
    task = task.with_stamped_note(["other"], base + timedelta(seconds=1), "bob")
    fenced_ref, other_ref = task.note_references()
    task = task.without_note(other_ref)
    assert task.note_references() == [fenced_ref]
    assert (task.section(NOTES) or "").endswith(f"### {fenced_ref}\n\n{fenced}")


def test_without_note_removes_duplicates_and_empty_section():
    """Removing a reference drops every entry with it and an emptied `## Notes`, so no orphan
    heading is left behind.
    """
    ref = "2026-01-01T00:00:00Z actor"
    task = base_task().with_section(NOTES, f"### {ref}\n\none\n\n### {ref}\n\ntwo")
    assert task.without_note(ref).section(NOTES) is None


@given(section=st.sampled_from((DESCRIPTION, PLAN, NOTES, SUMMARY)), text=BODY)
def test_with_section_keeps_text_in_its_section(section: SectionName, text: str):
    """Setting a section, even with heading-like or fenced text, changes only that section after a
    reparse, so user text can never leak into or overwrite another section.
    """
    task = base_task()
    try:
        edited = task.with_section(section, text)
    except TaskError:
        return
    reparsed = parse(edited.render())
    expected = "".join(_text_lines(text)).strip("\n")
    assert reparsed.section(section) == (expected or None)
    assert snapshot(reparsed, section) == snapshot(task, section)


@given(text=BODY)
def test_with_note_appends_to_notes_only(text: str):
    """Appending a note, even with heading-like or fenced text, changes only `## Notes`, so
    notes can never rewrite the description, criteria or plan.
    """
    task = base_task()
    try:
        edited = task.with_note(text)
    except TaskError:
        return
    reparsed = parse(edited.render())
    expected = "".join(_text_lines(text)).strip("\n")
    assert (reparsed.section(NOTES) or "").endswith(expected)
    assert snapshot(reparsed, NOTES) == snapshot(task, NOTES)
