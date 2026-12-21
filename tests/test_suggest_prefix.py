import re
from itertools import combinations

import pytest
from hypothesis import given
from hypothesis import strategies as st

from chitty.ids import PREFIX_RE, IdError, suggest_prefix

# Prefixes the person judged good for real project names.
ACCEPTED = {
    "plinth": {"PLTH"},
    "echonomicon": {"ECHO", "ECH", "ECHN"},
    "strigil": {"STRG"},
    "taidy": {"TDY"},
    "circuitry": {"CRCT", "CIRC"},
    "shelfpath": {"SHLF"},
    "injustice-league": {"INLG", "INJS", "INJL"},
    "singletoned-com": {"SNG", "SNGL"},
    "mullion": {"MLLN"},
}


@pytest.mark.parametrize("name", sorted(ACCEPTED))
def test_suggests_an_accepted_prefix(name):
    assert suggest_prefix(name, frozenset(), frozenset()) in ACCEPTED[name]


def test_avoids_taken_prefixes():
    first = suggest_prefix("plinth", frozenset(), frozenset())
    second = suggest_prefix("plinth", frozenset({first}), frozenset())
    assert second != first
    assert PREFIX_RE.fullmatch(second)
    assert second.startswith("P")


def test_splits_words_on_punctuation_and_camel_case():
    assert suggest_prefix("circuitry-lol", frozenset(), frozenset()) == suggest_prefix(
        "CircuitryLol", frozenset(), frozenset()
    )


def test_refuses_name_without_letters():
    with pytest.raises(IdError, match="no letters"):
        suggest_prefix("42", frozenset(), frozenset())


def test_refuses_when_every_candidate_is_taken():
    with pytest.raises(IdError, match="choose one by hand"):
        suggest_prefix("cv", frozenset({"CV"}), frozenset())


def test_moves_away_from_similar_taken_prefix():
    taken = suggest_prefix("plinth", frozenset(), frozenset())
    other = suggest_prefix("plinths", frozenset({taken}), frozenset())
    shared = sum(a == b for a, b in zip(taken[1:], other[1:]))
    assert shared <= 1, (taken, other)


def test_uses_the_word_that_tells_related_names_apart():
    group = frozenset({"cde-apps", "cde-apps-tofu"})
    taken = suggest_prefix("cde-apps", frozenset(), group)
    other = suggest_prefix("cde-apps-tofu", frozenset({taken}), group)
    assert "T" in other[1:], (taken, other)
    assert sum(a == b for a, b in zip(taken[1:], other[1:])) <= 1, (taken, other)


@st.composite
def prefix_inputs(draw):
    alphabet = "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789 -_."
    name = draw(st.text(alphabet=alphabet, max_size=10))
    group = frozenset(draw(st.lists(st.text(alphabet=alphabet, max_size=10), max_size=4)))
    letters = "".join(re.findall(r"[A-Za-z]", name)).upper()
    lengths = range(3, min(6, len(letters)) + 1) if len(letters) >= 3 else [len(letters)]
    candidates = {
        letters[0] + "".join(rest)
        for length in lengths
        if length
        for rest in combinations(letters[1:], length - 1)
    }
    own = (
        draw(st.sets(st.sampled_from(sorted(candidates)), max_size=len(candidates)))
        if candidates
        else set()
    )
    exhausted_length = draw(st.integers(min_value=0, max_value=6))
    exhausted = {candidate for candidate in candidates if len(candidate) <= exhausted_length}
    arbitrary = draw(
        st.sets(st.text(alphabet="ABCDEFGHIJKLMNOPQRSTUVWXYZ", min_size=1, max_size=6), max_size=5)
    )
    return name, group, frozenset(own | exhausted | arbitrary), candidates


@given(prefix_inputs())
def test_suggestion_obeys_candidate_rules(inputs):
    name, group, taken, candidates = inputs
    available = candidates - taken
    if not available:
        with pytest.raises(IdError):
            suggest_prefix(name, taken, group)
        return
    result = suggest_prefix(name, taken, group)
    assert result in available
    assert result == suggest_prefix(name, taken, group)
    if len(result) >= 5:
        assert not any(len(candidate) < len(result) for candidate in available)
