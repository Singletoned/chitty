import unittest
from datetime import UTC, date, datetime, timedelta

from hypothesis import given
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


class TestSectionProperty(unittest.TestCase):
    @given(
        st.lists(
            st.tuples(
                st.integers(min_value=0, max_value=2),
                st.sampled_from(("alice", "bob")),
                st.lists(
                    st.sampled_from(
                        (
                            "alpha",
                            "beta",
                            "### 2026-11-01T14:32:05Z fake",
                            "   ### 2026-11-01T14:32:05Z fake",
                        )
                    ),
                    min_size=1,
                    max_size=3,
                ),
            ),
            max_size=20,
        )
    )
    def test_stamped_writes(self, writes):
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
            invalid = any("### 2026-11-01T14:32:05Z fake" in text for text in texts)
            if invalid or (ref in refs and ref != refs[-1]):
                with self.assertRaises(TaskError):
                    task.with_stamped_note(texts, when, actor)
                self.assertEqual(task.render(), before)
                continue
            task = task.with_stamped_note(texts, when, actor)
            if not refs or ref != refs[-1]:
                refs.append(ref)
                entries[ref] = []
            entries[ref].extend(texts)
            task = parse(task.render())
            self.assertEqual(task.note_references(), refs)
            self.assertEqual(len(refs), len(set(refs)))
            notes = task.section(NOTES) or ""
            for reference, accepted in entries.items():
                body = notes.split(f"### {reference}\n\n", 1)[1].split("\n\n### ", 1)[0]
                self.assertEqual(body, "\n\n".join(accepted))

    @given(section=st.sampled_from((DESCRIPTION, PLAN, NOTES, SUMMARY)), text=BODY)
    def test_with_section_keeps_text_in_its_section(self, section: SectionName, text: str):
        task = base_task()
        try:
            edited = task.with_section(section, text)
        except TaskError:
            return
        reparsed = parse(edited.render())
        expected = "".join(_text_lines(text)).strip("\n")
        self.assertEqual(reparsed.section(section), expected or None)
        self.assertEqual(snapshot(reparsed, section), snapshot(task, section))

    @given(text=BODY)
    def test_with_note_appends_to_notes_only(self, text: str):
        task = base_task()
        try:
            edited = task.with_note(text)
        except TaskError:
            return
        reparsed = parse(edited.render())
        expected = "".join(_text_lines(text)).strip("\n")
        self.assertTrue((reparsed.section(NOTES) or "").endswith(expected))
        self.assertEqual(snapshot(reparsed, NOTES), snapshot(task, NOTES))


if __name__ == "__main__":
    unittest.main()
