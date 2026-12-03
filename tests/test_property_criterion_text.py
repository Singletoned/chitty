import string

import pytest
from hypothesis import given
from hypothesis import strategies as st

from chitty.ids import TaskId
from chitty.model import SECTION_ORDER, TaskError, parse
from tests.test_property_renumbering import criterion_bytes, section_bytes
from tests.ticket_strategies import ticket_texts


@st.composite
def criterion_cases(draw):
    source = draw(ticket_texts([TaskId("TASK", 1)]).filter(lambda text: bool(parse(text).criteria)))
    task = parse(source)
    index = draw(st.integers(min_value=1, max_value=len(task.criteria)))
    text = draw(st.text(alphabet=string.printable[:95], min_size=1).filter(str.strip))
    return task, index, text


@given(criterion_cases())
def test_text_and_checked(case):
    """Replacing a criterion's text stores the stripped text and keeps its checkbox state."""
    task, index, text = case
    result = parse(task.with_criterion_text(index, text).render())
    assert result.criteria[index - 1].text == text.strip()
    assert result.criteria[index - 1].checked == task.criteria[index - 1].checked


@given(criterion_cases())
def test_marker(case):
    """Replacing a criterion's text keeps its list marker bytes."""
    task, index, text = case
    result = task.with_criterion_text(index, text)
    assert criterion_bytes(result, index - 1)[3] == criterion_bytes(task, index - 1)[3]


@given(criterion_cases())
def test_other_items_and_sections(case):
    """Replacing one criterion's text leaves every other criterion and section byte-for-byte
    unchanged, so rewriting a reference touches nothing else.
    """
    task, index, text = case
    result = task.with_criterion_text(index, text)
    for i in range(len(task.criteria)):
        if i != index - 1:
            assert criterion_bytes(result, i) == criterion_bytes(task, i)
    for name in SECTION_ORDER:
        if name != "Acceptance Criteria":
            assert section_bytes(result, name) == section_bytes(task, name)


@given(criterion_cases())
def test_count(case):
    """Replacing a criterion's text never adds or removes criteria."""
    task, index, text = case
    assert len(task.with_criterion_text(index, text).criteria) == len(task.criteria)


@given(criterion_cases())
def test_idempotent(case):
    """Replacing a criterion with the same text twice gives the same file as doing it once."""
    task, index, text = case
    once = task.with_criterion_text(index, text)
    assert once.with_criterion_text(index, text).render() == once.render()


def test_invalid_arguments(subtests):
    """Out-of-range indexes, empty text and multi-line text are refused rather than corrupting the
    criteria list.
    """
    task = parse(
        "---\ntitle: Example\nstatus: todo\ncreated: 2024-01-01\n---\n\n"
        "## Description\n\nExample\n\n## Acceptance Criteria\n\n- [x] Example\n"
    )
    for index, text in [(0, "text"), (2, "text"), (1, ""), (1, "a\nb")]:
        with subtests.test(index=index, text=text), pytest.raises(TaskError):
            task.with_criterion_text(index, text)
