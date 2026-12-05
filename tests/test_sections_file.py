import pytest
from hypothesis import given
from hypothesis import strategies as st

from chitty.model import SectionsInput, TaskError, parse_sections_file, render_sections_file

line = st.text(alphabet=st.characters(whitelist_categories=("Ll", "Lu", "Nd")), min_size=1)
text = st.lists(line, min_size=1, max_size=4).map("\n".join) | st.sampled_from(
    ["### Heading\ntext", "before\n```\n## inside\n```\nafter", "a\n\nb"]
)
item = line


@given(
    description=st.one_of(st.none(), text),
    plan=st.one_of(st.none(), text),
    note=st.one_of(st.none(), text),
    summary=st.one_of(st.none(), text),
    criteria=st.lists(item, max_size=4).map(tuple),
    questions=st.lists(item, max_size=4).map(tuple),
)
def test_sections_round_trip(description, plan, note, summary, criteria, questions):
    value = SectionsInput(description, plan, note, summary, criteria, questions)
    assert parse_sections_file(render_sections_file(value)) == value


@pytest.mark.parametrize(
    ("text", "problem"),
    [
        ("preamble\n## Description\ntext\n", "before"),
        ("## Unknown\ntext\n", "Unknown"),
        ("## Plan\na\n## Plan\nb\n", "duplicate.*Plan"),
        ("## History\nentry\n", "History"),
        ("## Notes\n\n", "Notes"),
        ("## Acceptance Criteria\nnot an item\n", "Acceptance Criteria"),
        ("## Questions\n- \n", "Questions"),
    ],
)
def test_parse_sections_file_refusals(text, problem):
    with pytest.raises(TaskError, match=problem):
        parse_sections_file(text)


def test_parse_crlf_sections():
    text = (
        "## Description\nBefore\n```\n## inside\n```\nAfter\n\n"
        "## Acceptance Criteria\n- first\n2. second\n"
    )
    assert parse_sections_file(text.replace("\n", "\r\n")) == SectionsInput(
        description="Before\n```\n## inside\n```\nAfter",
        criteria=("first", "second"),
    )


def test_list_markers_and_notes():
    parsed = parse_sections_file(
        "## Acceptance Criteria\n- first\n* second\n42. third\n\n"
        "## Questions\n1. why?\n\n## Notes\n### Heading\ncontent\n"
    )
    assert parsed.criteria == ("first", "second", "third")
    assert parsed.questions == ("why?",)
    assert parsed.note == "### Heading\ncontent"
