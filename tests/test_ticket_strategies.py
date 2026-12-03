import re

import pytest
from hypothesis import Phase, find, given, settings

from chitty.ids import TaskId
from chitty.model import parse
from tests.ticket_strategies import ticket_texts

IDS = [TaskId.parse("TASK-1"), TaskId.parse("TASK-22")]


@given(ticket_texts(IDS))
def test_round_trip(text):
    """Rendering a parsed generated ticket is stable, so tickets survive repeated edits."""
    rendered = parse(text).render()
    assert parse(rendered).render() == rendered


def test_empty_ids():
    """`ticket_texts` refuses an empty ID list, since it needs IDs to put in tickets."""
    with pytest.raises(ValueError):
        ticket_texts([])


def check_find(predicate):
    # Generate only: shrinking each match takes nearly all the time and its result is unused.
    find(
        ticket_texts(IDS),
        predicate,
        settings=settings(max_examples=2000, deadline=None, phases=[Phase.generate]),
    )


def test_uppercase_checked():
    """The ticket generator can draw an `[X]` checkbox, so tests cover upper-case ticks."""
    check_find(lambda text: "\n- [X] " in text)


def test_continuation():
    """The ticket generator can draw criteria with continuation lines."""
    check_find(lambda text: re.search(r"(?m)^- \[[ xX]\] .+\n  Text ", text) is not None)


def test_difficulty_present():
    """The ticket generator can draw a `difficulty` field."""
    check_find(lambda text: "\ndifficulty: " in text)


def test_plan_present():
    """The ticket generator can draw a `## Plan` section."""
    check_find(lambda text: "\n## Plan\n" in text)


def test_plan_absent():
    """The ticket generator can draw tickets without a `## Plan` section."""
    check_find(lambda text: "\n## Plan\n" not in text)


def test_title_id():
    """The ticket generator can put a known ID in the title, to test reference rewriting."""
    check_find(lambda text: has_id(parse(text).frontmatter.title))


def test_labels_id():
    """The ticket generator can put a known ID in a label."""
    check_find(lambda text: any(has_id(x) for x in parse(text).frontmatter.labels))


def test_owner_id():
    """The ticket generator can put a known ID in the owner."""
    check_find(lambda text: has_id(parse(text).frontmatter.owner or ""))


def test_depends_on_id():
    """The ticket generator can draw dependencies on known IDs."""
    check_find(lambda text: any(TaskId.parse(x) in IDS for x in parse(text).frontmatter.depends_on))


def test_moved_from_id():
    """The ticket generator can draw a `moved_from` naming a known ID."""
    check_find(lambda text: id_field_matches(parse(text).frontmatter.moved_from))


def test_suffix_dash():
    """The ticket generator can draw an ID followed by a dash, a near miss for rewriting."""
    check_find(lambda text: "TASK-1-x" in text and "TASK-12" not in text)


def test_suffix_letter():
    """The ticket generator can draw an ID followed by a letter, a near miss for rewriting."""
    check_find(lambda text: "TASK-1A" in text and "TASK-12" not in text)


def test_prefix_letter():
    """The ticket generator can draw an ID preceded by a letter, a near miss for rewriting."""
    check_find(lambda text: "XTASK-1" in text and "TASK-12" not in text)


def test_prefix_dash():
    """The ticket generator can draw an ID preceded by a dash, a near miss for rewriting."""
    check_find(lambda text: "X-TASK-1" in text and "TASK-12" not in text)


def id_field_matches(value):
    return value is not None and TaskId.parse(value) in IDS


def has_id(value):
    return any(
        re.search(r"(?<![A-Za-z0-9-])" + re.escape(str(x)) + r"(?![A-Za-z0-9])", value) for x in IDS
    )
