from hypothesis import given, settings
from hypothesis import strategies as st

from chitty.config import PROJECT_NAME_RE
from chitty.ids import TaskId, ticket_references
from tests import examples

PREFIXES = ("TASK", "TASKS", "HUMAN")
SEPARATORS = (" ", "\n", ",", ".", "`", "(", ")")


@settings(max_examples=examples(150))
@given(st.lists(st.tuples(st.sampled_from(PREFIXES), st.integers(1, 9999)), max_size=30), st.data())
def test_ids_are_returned_once_in_first_appearance_order(parts, data):
    """`ticket_references` returns each ID once, in order of first appearance, whatever separates
    them.
    """
    separators = data.draw(
        st.lists(
            st.sampled_from(SEPARATORS),
            min_size=max(0, len(parts) - 1),
            max_size=max(0, len(parts) - 1),
        )
    )
    text = "".join(
        ("" if index == 0 else separators[index - 1]) + f"{prefix}-{number}"
        for index, (prefix, number) in enumerate(parts)
    )
    expected = list(dict.fromkeys(TaskId(prefix, number) for prefix, number in parts))
    assert ticket_references(text, PREFIXES, foreign=()) == expected


@settings(max_examples=examples(100))
@given(
    st.lists(
        st.tuples(st.sampled_from(PREFIXES), st.integers(1, 9999)),
        min_size=1,
        max_size=15,
        unique=True,
    ),
    st.sampled_from("ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-"),
    st.data(),
)
def test_preceding_ascii_word_or_hyphen_character_blocks_one_reference(parts, char, data):
    """A letter, digit or hyphen just before an ID stops it counting, so words such as `XTASK-1` are
    not references.
    """
    selected = data.draw(st.integers(min_value=0, max_value=len(parts) - 1))
    fragments = [f"{prefix}-{number}" for prefix, number in parts]
    fragments[selected] = char + fragments[selected]
    text = " ".join(fragments)
    expected = [
        TaskId(prefix, number) for index, (prefix, number) in enumerate(parts) if index != selected
    ]
    assert ticket_references(text, PREFIXES, foreign=()) == expected


@settings(max_examples=examples(200))
@given(st.text(), st.sets(st.text(alphabet="ABCDEFGHIJKLMNOPQRSTUVWXYZ", min_size=1)))
def test_arbitrary_text_never_raises_and_matches_requested_prefix(text, prefixes):
    """`ticket_references` never fails on any text and returns only IDs that appear in it with a
    requested prefix.
    """
    result = ticket_references(text, prefixes, foreign=())
    assert all(task_id.prefix in prefixes for task_id in result)
    assert all(str(task_id) in text.upper() for task_id in result)


@settings(max_examples=examples(150))
@given(
    st.lists(st.tuples(st.sampled_from(PREFIXES), st.integers(1, 9999)), max_size=30),
    st.from_regex(PROJECT_NAME_RE, fullmatch=True),
    st.data(),
)
def test_foreign_qualified_references_are_excluded(parts, name, data):
    """IDs written after another project's name are left out, so references to other repositories
    are not taken for local tickets.
    """
    separators = data.draw(
        st.lists(st.sampled_from(SEPARATORS), min_size=len(parts), max_size=len(parts))
    )
    qualified = data.draw(st.lists(st.booleans(), min_size=len(parts), max_size=len(parts)))
    quotes = data.draw(st.lists(st.booleans(), min_size=len(parts), max_size=len(parts)))
    fragments = [
        (name.title() + " " + ("`" if quote else "") if foreign else "") + f"{prefix}-{number}"
        for (prefix, number), foreign, quote in zip(parts, qualified, quotes, strict=True)
    ]
    text = "".join(
        ("," if foreign and sep == "." else sep) + fragment
        for sep, fragment, foreign in zip(separators, fragments, qualified, strict=True)
    )
    expected = list(
        dict.fromkeys(
            TaskId(*part) for part, foreign in zip(parts, qualified, strict=True) if not foreign
        )
    )
    all_ids = list(dict.fromkeys(TaskId(*part) for part in parts))
    assert ticket_references(text, PREFIXES, foreign=(name,)) == expected
    assert ticket_references(text, PREFIXES, foreign=()) == all_ids


def test_foreign_name_boundary(subtests):
    """A project name excludes an ID only as a whole word, in any case, followed by one space; other
    spacing or a joined name keeps the reference.
    """
    for text in (
        "x_other TASK-9",
        ".other TASK-9",
        "other\nTASK-9",
        "other \nTASK-9",
        "other\tTASK-9",
        "other  TASK-9",
    ):
        with subtests.test(text=text):
            assert ticket_references(text, PREFIXES, foreign=("other",)) == [TaskId("TASK", 9)]
    assert ticket_references("OTHER `TASK-9`", PREFIXES, foreign=("other",)) == []


def test_documented_examples(subtests):
    """`ticket_references` handles the documented edge cases: punctuation, suffix letters,
    lowercase, leading zeros and look-alikes such as `UTF-8`.
    """
    cases = {
        "see TASK-12.": ["TASK-12"],
        "`TASK-12`": ["TASK-12"],
        "TASK-1-2": ["TASK-1"],
        "TASK-12a": ["TASK-12A"],
        "TASKS-3": ["TASKS-3"],
        "XTASK-12": [],
        "task-12": [],
        "a-TASK-1": [],
        "TASK-012": [],
        "UTF-8": [],
    }
    for text, expected in cases.items():
        with subtests.test(text=text):
            assert ticket_references(text, PREFIXES, foreign=()) == [
                TaskId.parse(item) for item in expected
            ]
