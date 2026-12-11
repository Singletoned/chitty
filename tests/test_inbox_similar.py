import math
import re

from hypothesis import given
from hypothesis import strategies as st

from chitty.inbox import STOP_WORDS, similar_tickets


def reference(query, candidates):
    def words(text):
        return {w for w in re.findall(r"[^\W_]+", text.lower()) if len(w) >= 3} - STOP_WORDS

    query_words = words(query)
    documents = [(ident, words(text)) for ident, text in candidates]
    scores = []
    for ident, document in documents:
        score = sum(
            math.log(1 + len(documents) / sum(word in doc for _, doc in documents))
            for word in sorted(query_words & document)
        )
        if score:
            scores.append((ident, score))
    return [ident for ident, _ in sorted(scores, key=lambda pair: -pair[1])[:3]]


@given(st.text(max_size=80), st.lists(st.text(max_size=80), max_size=10))
def test_similar_reference(query, texts):
    candidates = [(str(i), text) for i, text in enumerate(texts)]
    assert similar_tickets(query, candidates) == reference(query, candidates)


@given(
    st.lists(st.text(alphabet="abcdefghijklmnopqrstuvwxyz", min_size=3, max_size=8), max_size=8),
    st.lists(
        st.lists(
            st.text(alphabet="abcdefghijklmnopqrstuvwxyz", min_size=3, max_size=8), max_size=8
        ),
        max_size=8,
    ),
)
def test_case_and_separators(query, documents):
    candidates = [(str(i), " ".join(words)) for i, words in enumerate(documents)]
    changed = [(str(i), "!!! ".join(words).upper()) for i, words in enumerate(documents)]
    assert similar_tickets(" ".join(query), candidates) == similar_tickets(
        "...".join(query).upper(), changed
    )


def test_rare_word_outweighs_common_words():
    assert (
        similar_tickets(
            "alpha beta gamma", [("A", "alpha")] + [(x, "beta gamma") for x in "BCDEF"]
        )[0]
        == "A"
    )
