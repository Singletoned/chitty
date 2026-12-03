import re

import pytest
from hypothesis import given
from hypothesis import strategies as st

from chitty.errors import ChittyError
from chitty.store import replace_pairs

PART = st.text(alphabet="abcXYZ.*+?[]()\\1", min_size=1, max_size=12)
SPACE = st.text(alphabet=" \t\n", min_size=1, max_size=5)
NEW = st.text(alphabet="abc\\1 ", max_size=20)


@given(PART, PART, SPACE, SPACE, NEW)
def test_rewrapped_literal_replacement(left, right, original_space, wrapped_space, new):
    """`--replace-in-description` finds OLD after the description is re-wrapped, treating regex
    characters literally, so agents can quote text as they saw it before formatting.
    """
    old = left + original_space + right
    wrapped = left + wrapped_space + right
    text = "<" + wrapped + ">"
    pattern = r"\s+".join(re.escape(part) for part in re.split(r"\s+", old))
    matches = list(re.finditer(pattern, text))
    assert [(m.start(), m.end()) for m in matches] == [(1, 1 + len(wrapped))]
    assert replace_pairs(text, [(old, new)]) == "<" + new + ">"


@given(PART, PART, NEW)
def test_exact_precedence(left, right, new):
    """An exact match wins over a whitespace-flexible one, so a replacement never lands on the
    wrong copy of similar text.
    """
    old = left + " " + right
    variant = left + "\n  " + right
    assert replace_pairs(old + "|" + variant, [(old, new)]) == new + "|" + variant


@given(PART, PART, st.integers(min_value=0, max_value=5).filter(lambda n: n != 1))
def test_flexible_refusals(left, right, count):
    """A whitespace-flexible OLD that matches zero or several times is refused with the count,
    so an ambiguous replacement never edits the wrong place.
    """
    old = left + " " + right
    text = "|".join([left + "\n" + right] * count)
    with pytest.raises(ChittyError, match=rf"found {count} of "):
        replace_pairs(text, [(old, "x")])


@given(st.sampled_from([" a b", "a b ", " ", "\t\n", "word"]))
def test_boundary_and_whitespace_only_are_exact_only(old):
    """OLD with outer or only whitespace, or no inner space, is matched exactly, so flexible
    matching never widens to surprising text.
    """
    with pytest.raises(ChittyError, match="found 0 of "):
        replace_pairs("a\nb", [(old, "x")])


@given(PART, PART, NEW)
def test_ordered_wrapped_pairs(left, right, new):
    """Pairs apply in order and each sees earlier results, so a later pair can match text an
    earlier pair introduced, and ambiguity is still refused.
    """
    old = left + " " + right
    wrapped = left + "\n" + right
    assert replace_pairs("seed", [("seed", wrapped), (old, new)]) == new
    with pytest.raises(ChittyError, match="found 2 of "):
        replace_pairs("seed", [("seed", wrapped + "|" + wrapped), (old, new)])
