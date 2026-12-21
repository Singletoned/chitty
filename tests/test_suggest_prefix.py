import pytest

from chitty.ids import PREFIX_BLOCKLIST, PREFIX_RE, IdError, suggest_prefix


def test_suggests_consonant_prefix_keeping_final_cluster():
    assert suggest_prefix("plinth", frozenset()) == "PLTH"


def test_avoids_taken_prefixes():
    first = suggest_prefix("plinth", frozenset())
    second = suggest_prefix("plinth", frozenset({first}))
    assert second != first
    assert PREFIX_RE.fullmatch(second)
    assert second.startswith("P")


def test_never_suggests_blocked_prefix():
    assert suggest_prefix("shit", frozenset()) not in PREFIX_BLOCKLIST


def test_splits_words_on_punctuation_and_camel_case():
    assert suggest_prefix("circuitry-lol", frozenset()) == suggest_prefix(
        "CircuitryLol", frozenset()
    )


def test_refuses_name_without_letters():
    with pytest.raises(IdError, match="no letters"):
        suggest_prefix("42", frozenset())


def test_refuses_when_every_candidate_is_taken():
    with pytest.raises(IdError, match="choose one by hand"):
        suggest_prefix("cv", frozenset({"CV"}))
