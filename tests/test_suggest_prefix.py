import pytest

from chitty.ids import PREFIX_BLOCKLIST, PREFIX_RE, IdError, suggest_prefix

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
    assert suggest_prefix(name, frozenset()) in ACCEPTED[name]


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
